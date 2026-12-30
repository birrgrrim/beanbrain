import asyncio
import json
import re
from collections import defaultdict

import httpx

from ..schemas import ScrapeResult
from .base import BaseScraper

SITE = "https://madheadscoffee.com"
CDN = "https://api.madheadscoffee.com/cdn"
COFFEE_CATEGORY = 3

# Properties of a product, and options of its variants, have these IDs on the site.
COUNTRY, FLAVOUR, PROCESS, SCORE = 16, 32, 39, 29
SWEETNESS, ACIDITY, BITTERNESS = 35, 34, 33
ROAST, GRIND = 27, 31
COMMENTS = (13, 14)
WHOLE_BEANS = "У зерні"

# What makes the data of a SvelteKit page a JavaScript literal and not JSON:
# keys without quotes, numbers like .5, and values like void 0 and new Map([…]).
JS_ONLY = re.compile(
    r'"(?:[^"\\]|\\.)*"'
    r"|(?<=[{,])(?P<key>[A-Za-z_$][\w$]*):"
    r"|(?<=[:,\[])(?P<minus>-?)(?P<fraction>\.\d+)"
    r"|\bnew Date\((?P<date>\d+)\)"
    r"|(?P<nothing>\bvoid 0\b|\bundefined\b|\bnew \w+\(\))"
    r"|(?P<wrapper>\bnew \w+\(|\))"
)


def _to_json(match: re.Match) -> str:
    if match["key"]:
        return f'"{match["key"]}":'
    if match["fraction"]:
        return f"{match['minus']}0{match['fraction']}"
    if match["date"]:
        return match["date"]
    if match["nothing"]:
        return "null"
    return "" if match["wrapper"] else match[0]


def page_data(html: str) -> dict:
    """What the page was made from: `product` on a product page, `welcome` on the first one."""
    match = re.search(r"const data = (\[.*?\]);\n", html, re.DOTALL)
    if not match:
        raise ValueError("Could not find SvelteKit data in page")
    try:
        parts = json.loads(JS_ONLY.sub(_to_json, match[1]))
    except json.JSONDecodeError as error:
        raise ValueError(f"Could not read SvelteKit data in page: {error}") from error
    result: dict = {}
    for part in parts:
        result |= (part or {}).get("data") or {}
    return result


def _characteristics(product: dict) -> dict[int, list[dict[str, str]]]:
    """Labels in each language by property."""
    found = defaultdict(list)
    for item in product["characteristics"]:
        labels = {i["lang"]: i["label"].strip() for i in item["option"]["i18n"]}
        found[item["option"]["property_id"]].append({k: v for k, v in labels.items() if v})
    return found


def _options(variant: dict) -> dict[int, str]:
    return {o["option"]["property_id"]: o["option"]["label"] for o in variant["options"]}


def _number(text: str | None) -> float | None:
    """The first number of "8/10"."""
    match = re.match(r"\s*(\d+(?:[.,]\d+)?)", text or "")
    return float(match[1].replace(",", ".")) if match else None


ROASTS = {"фільтр": "Filter", "еспресо": "Espresso"}


def _roast(variant: dict) -> str | None:
    label = _options(variant).get(ROAST)
    return ROASTS.get(label.strip().lower(), label) if label else None


def is_coffee(product: dict) -> bool:
    return any(item["option"]["property_id"] in (COUNTRY, FLAVOUR) for item in product["characteristics"])


def read_product(product: dict, slug: str | None = None) -> ScrapeResult:
    """The bag that a link leads to. One coffee may be sold roasted for espresso and for filter."""
    if not is_coffee(product):
        raise ValueError("This product is not coffee")
    variants = product["variants"]
    variant = next((v for v in variants if v["slug"] == slug), None) or next(iter(variants), None)
    found = _characteristics(product)

    def text(property_id: int, language: str = "en") -> str | None:
        return next((labels[language] for labels in found[property_id] if language in labels), None)

    def of_ten(property_id: int) -> int | None:
        number = _number(text(property_id))
        return None if number is None else round(number)

    names = {i["lang"]: i["label"].strip() for i in product["i18n"] if i["label"].strip()}
    flavours = [labels for labels in found[FLAVOUR] if labels]
    photo = next(iter(product["photos"]), None)
    comments = next((labels for p in COMMENTS for labels in found[p] if labels), {})
    return ScrapeResult(
        name=names.get("en") or product["label"].strip(),
        roastery="MadHeads",
        origin=text(COUNTRY),
        process=text(PROCESS),
        roast_level=(_roast(variant) if variant else None) or text(ROAST),
        roastery_url=f"{SITE}/p/{variant['slug'] if variant else slug}",
        image_url=f"{CDN}{photo['path']}large.{photo['ext']}" if photo else None,
        score=_number(text(SCORE)),
        sweetness=of_ten(SWEETNESS),
        acidity=of_ten(ACIDITY),
        bitterness=of_ten(BITTERNESS),
        price=variant["price_retail"] if variant else None,
        price_wholesale=variant["price_wholesale"] if variant else None,
        weight=variant["weight"] if variant else None,
        available=product["is_visible"] and any(v["availability"] == "InStock" for v in variants),
        flavor_descriptors={
            "en": [labels.get("en") or labels["uk"] for labels in flavours],
            "uk": [labels.get("uk") or labels["en"] for labels in flavours],
        }
        if flavours
        else {},
        name_i18n=names,
        roaster_comment=comments,
    )


def read_catalogue(html: str) -> list[ScrapeResult]:
    """Every coffee on sale: the smallest bag of whole beans of each roast."""
    results = []
    for category in page_data(html)["welcome"]["categories"]:
        if category["id"] != COFFEE_CATEGORY:
            continue
        for product in category["products"]:
            if not is_coffee(product) or not product["is_visible"]:
                continue
            bags = [v for v in product["variants"] if v["is_visible"] and v["availability"] == "InStock"]
            bags.sort(key=lambda v: (_options(v).get(GRIND) != WHOLE_BEANS, v["weight"]))
            roasts = {_roast(bag): bag for bag in reversed(bags)}
            results += [read_product(product, bag["slug"]) for bag in roasts.values()]
    return results


class MadHeadsScraper(BaseScraper):
    @staticmethod
    def can_handle(url: str) -> bool:
        return "madheadscoffee.com" in url

    @staticmethod
    async def _fetch_with_retry(url: str, retries: int = 3, timeout: float = 15) -> httpx.Response:
        """Fetch URL with exponential backoff on transient errors."""
        delays = [1, 3, 9]
        for attempt in range(retries):
            try:
                async with httpx.AsyncClient(follow_redirects=True, timeout=timeout) as client:
                    resp = await client.get(url)
                if resp.status_code == 404:
                    raise ValueError("Product page not found")
                resp.raise_for_status()
                return resp
            except (httpx.TimeoutException, httpx.ConnectError, httpx.ReadError) as e:
                if attempt == retries - 1:
                    if isinstance(e, httpx.TimeoutException):
                        raise ConnectionError("Roastery site timed out") from e
                    raise ConnectionError("Could not connect to roastery site") from e
                await asyncio.sleep(delays[attempt])
            except httpx.HTTPStatusError as e:
                if e.response.status_code >= 500 and attempt < retries - 1:
                    await asyncio.sleep(delays[attempt])
                    continue
                raise ValueError(f"Roastery returned error {e.response.status_code}") from e
        raise ConnectionError("Could not connect to roastery site")

    async def scrape(self, url: str) -> ScrapeResult:
        match = re.search(r"/p/([\w-]+)", url)
        if not match:
            raise ValueError(f"Cannot extract product slug from URL: {url}")
        response = await self._fetch_with_retry(f"{SITE}/en/p/{match[1]}")
        product = page_data(response.text).get("product")
        if not product:
            raise ValueError("Product page not found")
        return read_product(product, match[1])

    async def catalogue(self) -> list[ScrapeResult]:
        # The first page of the site has all products in it, about 9 MB.
        response = await self._fetch_with_retry(f"{SITE}/en", timeout=60)
        return await asyncio.to_thread(read_catalogue, response.text)
