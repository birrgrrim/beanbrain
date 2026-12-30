import io

import pytest
from PIL import Image

from app.config import FRONTEND_DIR


@pytest.fixture()
def site(client):
    FRONTEND_DIR.mkdir(exist_ok=True)
    (FRONTEND_DIR / "200.html").write_text("the page")
    client.base_url = "http://testserver"
    return client


@pytest.mark.parametrize("path", ["/", "/coffees/5"])
def test_pages(site, path):
    response = site.get(path)
    assert (response.status_code, response.text) == (200, "the page")


@pytest.mark.parametrize("path", ["/api/nothing", "/avatars/nothing.png", "/img/nothing.png", "/_app/nothing.js"])
def test_missing_files_are_not_pages(site, path):
    assert site.get(path).status_code == 404


def test_uploaded_avatar_is_served(site):
    picture = io.BytesIO()
    Image.new("RGB", (300, 200), "brown").save(picture, "PNG")
    response = site.post("/api/avatars/upload", files={"file": ("a.png", picture.getvalue(), "image/png")})
    served = site.get(response.json()["path"])
    assert served.status_code == 200
    assert Image.open(io.BytesIO(served.content)).format == "PNG"
