# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright>=1.50", "pillow>=12"]
# ///
"""Photograph a running demo with the installed Chrome.

    make demo LANGUAGE=uk
    uv run scripts/screenshots.py --language uk OUT_DIR

It refuses anything but a demo, so it cannot photograph a real diary by mistake.
"""

import argparse
import io
from pathlib import Path

from PIL import Image
from playwright.sync_api import Page, sync_playwright

# Name of the picture: page, coffee to open, what to photograph (None is the whole window).
WORK = ".parts > .dark"  # the photo of the bag, with the grind or the ratings
SHOTS = {
    "home": ("/", None, None),
    "brew": ("/", "Red Tractor", WORK),
    "new": ("/", "Kingfisher", WORK),
    "cleaning": ("/", "Two Volcanoes", WORK),
    "taste": ("/all", "Grandma's Orchard", WORK),
    "buy": ("/all", None, None),
}


def photograph(page: Page, base: str, name: str) -> Image.Image:
    path, coffee, part = SHOTS[name]
    page.goto(base + path)
    page.locator(".card").first.wait_for()
    if coffee:
        page.locator(".card", has_text=coffee).click()
        page.locator(WORK).wait_for()
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(700)
    if part:
        # From the edge of the window: the ground reaches further than the element.
        box = page.locator(part).bounding_box()
        clip = {"x": 0, "y": box["y"], "width": box["x"] + box["width"], "height": box["height"]}
        content = page.screenshot(full_page=True, clip=clip)
    else:
        content = page.screenshot()
    return Image.open(io.BytesIO(content)).convert("RGB")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--language", choices=("en", "uk"), default="en")
    parser.add_argument("--port", type=int, default=42003)
    options = parser.parse_args()
    base = f"http://127.0.0.1:{options.port}"
    options.out.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        for device, size in {"": (1280, 800), "-phone": (390, 844)}.items():
            context = browser.new_context(
                viewport={"width": size[0], "height": size[1]},
                device_scale_factor=2,
                locale=options.language,
                timezone_id="Europe/Kyiv",
            )
            coffees = context.request.get(f"{base}/api/coffees/").json()
            if not coffees or any("//demo.invalid/" not in (c["image_url"] or "") for c in coffees):
                raise SystemExit("This is not a demo")
            page = context.new_page()
            for name in SHOTS:
                photograph(page, base, name).save(options.out / f"{name}{device}.webp", quality=84)
            context.close()
        browser.close()


if __name__ == "__main__":
    main()
