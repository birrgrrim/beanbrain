import time

from ..schemas import ScrapeResult
from .base import BaseScraper
from .madheads import MadHeadsScraper

SCRAPERS: list[type[BaseScraper]] = [
    MadHeadsScraper,
]
CATALOGUE_SECONDS = 3600
_catalogue: tuple[float, list[ScrapeResult]] | None = None


async def scrape_url(url: str) -> ScrapeResult:
    for scraper_cls in SCRAPERS:
        if scraper_cls.can_handle(url):
            scraper = scraper_cls()
            return await scraper.scrape(url)
    raise ValueError(f"No scraper available for URL: {url}")


async def catalogue() -> list[ScrapeResult]:
    """All coffee that the known roasteries sell, read at most once an hour."""
    global _catalogue
    if _catalogue is None or time.monotonic() - _catalogue[0] > CATALOGUE_SECONDS:
        found = [coffee for scraper in SCRAPERS for coffee in await scraper().catalogue()]
        _catalogue = (time.monotonic(), found)
    return _catalogue[1]
