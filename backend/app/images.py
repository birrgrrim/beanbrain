"""Local copies of the photos of bags, so they are sharp, small and outlive the shop's page."""

import hashlib
import io
import logging
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from PIL import Image

from .config import IMAGE_DIR

logger = logging.getLogger(__name__)

# Only known shops: the server must not fetch whatever address somebody types in.
HOSTS = {"api.madheadscoffee.com"}
MAX_BYTES = 20_000_000
SIZE = 900


def local_image(url: str) -> Path | None:
    """The local copy of a photo, made on first use. None if there cannot be one."""
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in HOSTS:
        return None
    path = IMAGE_DIR / f"{hashlib.sha256(url.encode()).hexdigest()[:20]}.webp"
    if path.exists():
        return path
    try:
        content = fetch(url.replace("/large.", "/original."))
        IMAGE_DIR.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=IMAGE_DIR, suffix=".partial", delete=False) as partial:
            partial.write(shrink(content))
        Path(partial.name).chmod(0o644)
        Path(partial.name).replace(path)
    except (httpx.HTTPError, OSError, ValueError) as error:
        logger.warning("No local copy of %s: %s", url, error)
        return None
    return path


def fetch(url: str) -> bytes:
    with httpx.stream("GET", url, timeout=20) as response:
        response.raise_for_status()
        content = bytearray()
        for chunk in response.iter_bytes():
            content += chunk
            if len(content) > MAX_BYTES:
                raise ValueError("too large")
    return bytes(content)


def shrink(content: bytes) -> bytes:
    with Image.open(io.BytesIO(content)) as source:
        picture = crop_bag(source.convert("RGBA"))
    picture.thumbnail((SIZE, SIZE))
    result = io.BytesIO()
    picture.save(result, "WEBP", quality=82)
    return result.getvalue()


def crop_bag(picture: Image.Image) -> Image.Image:
    """Cuts the empty space around a dark bag on a light background."""
    flat = Image.new("RGBA", picture.size, "white")
    flat.alpha_composite(picture)
    dark = flat.convert("L").point(lambda value: 255 if value < 70 else 0)
    width, height = dark.size
    # One row or column of pixels, each the average of what it replaces.
    rows = dark.resize((1, height), Image.Resampling.BOX).tobytes()
    columns = dark.resize((width, 1), Image.Resampling.BOX).tobytes()
    ys = [y for y, value in enumerate(rows) if value > 255 * 0.55]
    xs = [x for x, value in enumerate(columns) if value > 255 * 0.45]
    if not xs or not ys or xs[-1] - xs[0] < width * 0.4 or ys[-1] - ys[0] < height * 0.4:
        return picture
    edge = int(width * 0.018)
    return picture.crop((xs[0] + edge, ys[0] + edge, xs[-1] - edge, ys[-1] - edge))
