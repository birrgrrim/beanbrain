"""Bags at home, flavours and roasteries read from a site, photos."""

import io
from unittest.mock import AsyncMock, patch

import pytest
from PIL import Image

from app import images
from app.schemas import ScrapeResult

PAGE = ScrapeResult(
    name="Test Bean",
    roastery="Mad Heads Coffee",
    origin="ETHIOPIA",
    roastery_url="https://madheadscoffee.com/p/test",
    flavor_descriptors={
        # The first letter of these is Cyrillic, as on the site.
        "en": ["\u0421ranberry", "\u0421arcade", "Raisins", "Peach"],
        "uk": ["Чорниця", "Каркаде", "Родзинки", "Персик"],
    },
)


@pytest.fixture()
def coffee_ids(client):
    roastery = client.post("/roasteries/", json={"name": "MadHeads"}).json()["id"]
    return [
        client.post("/coffees/", json={"name": name, "roastery_id": roastery, "in_stock": True}).json()["id"]
        for name in ("One", "Two")
    ]


def add(client, page=PAGE):
    with patch("app.routers.coffees.scrape_url", new=AsyncMock(return_value=page)):
        return client.post("/coffees/from-url", json={"url": page.roastery_url})


def test_several_bags_are_open(client, coffee_ids):
    for coffee_id in coffee_ids:
        assert client.post(f"/coffees/{coffee_id}/open").status_code == 200
    opened = {c["name"] for c in client.get("/coffees/").json() if c["opened_at"]}
    assert opened == {"One", "Two"}


def test_finished_bag_is_not_at_home(client, coffee_ids):
    client.post(f"/coffees/{coffee_ids[0]}/open")
    coffee = client.post(f"/coffees/{coffee_ids[0]}/finish").json()
    assert (coffee["in_stock"], coffee["opened_at"]) == (False, None)


def test_bag_that_left_home_is_not_open(client, coffee_ids):
    client.post(f"/coffees/{coffee_ids[0]}/open")
    assert client.put(f"/coffees/{coffee_ids[0]}", json={"in_stock": False}).json()["opened_at"] is None


def test_add_from_url(client, coffee_ids):
    coffee = add(client).json()
    assert coffee["in_stock"] is True
    assert coffee["origin_ref"]["name_en"] == "Ethiopia"
    assert coffee["roastery_ref"]["name"] == "MadHeads"
    # The site calls blueberries "Cranberry" in English.
    assert {d["name"] for d in coffee["roastery_descriptors"]} == {"Blueberry", "Carcade", "Raisin", "Peach"}
    carcade = next(d for d in client.get("/descriptors/").json() if d["name"] == "Carcade")
    assert carcade["name_uk"] == "Каркаде"


def test_buying_again_keeps_one_coffee(client):
    first = add(client).json()
    client.post(f"/coffees/{first['id']}/finish")
    again = add(client).json()
    assert (again["id"], again["in_stock"]) == (first["id"], True)
    assert len(client.get("/coffees/").json()) == 1


def test_unknown_site_is_refused(client):
    response = client.post("/coffees/from-url", json={"url": "https://example.com/coffee"})
    assert response.status_code == 400


def test_flavours_by_name(client, coffee_ids):
    coffee = client.put(f"/coffees/{coffee_ids[0]}", json={"flavors": ["персик", "peach", "Yuzu"]}).json()
    assert {d["name"] for d in coffee["roastery_descriptors"]} == {"Peach", "Yuzu"}


def test_rating_again_keeps_the_comment(client, coffee_ids):
    taster = client.post("/tasters/", json={"name": "Alex"}).json()["id"]
    setup = client.post("/brew-setups/", json={"method_type": "espresso", "manufacturer": "Test"}).json()["id"]
    url = f"/coffees/{coffee_ids[0]}/reviews/"
    rating = {"taster_id": taster, "brew_setup_id": setup, "rating": 7}
    client.put(url, json={**rating, "comment": "Nice"})
    assert client.put(url, json={**rating, "rating": 8}).json()["comment"] == "Nice"
    assert client.put(url, json={**rating, "comment": None}).json()["comment"] is None
    # Neither the person nor the setup can be deleted while the rating needs them.
    assert client.delete(f"/tasters/{taster}").status_code == 409
    assert client.delete(f"/brew-setups/{setup}").status_code == 409


def test_grind_history(client, coffee_ids):
    grinder = client.post("/grinders/", json={"manufacturer": "Test"}).json()["id"]
    setup = client.post("/brew-setups/", json={"method_type": "espresso", "manufacturer": "Test"}).json()["id"]
    url = f"/coffees/{coffee_ids[0]}/settings/"
    gear = {"grinder_id": grinder, "brew_setup_id": setup}
    client.post(url, json={**gear, "setting": 18})
    client.post(url, json={**gear, "setting": 17.5, "seconds": 27, "grams": 36, "notes": "Better"})
    assert client.post(url, json={**gear, "setting": 17, "seconds": 0}).status_code == 422
    coffee = client.get(f"/coffees/{coffee_ids[0]}").json()
    kept = [(s["setting"], s["seconds"], s["grams"], s["notes"]) for s in coffee["grinder_settings"]]
    assert kept == [(18, None, None, None), (17.5, 27, 36, "Better")]
    assert client.delete(f"/grinders/{grinder}").status_code == 409


def photo(size=(1600, 1600), bag=(300, 100, 1300, 1500)):
    picture = Image.new("RGB", size, "white")
    if bag:
        picture.paste("black", bag)
    content = io.BytesIO()
    picture.save(content, "PNG")
    return content.getvalue()


def test_photo_is_kept(client, coffee_ids, monkeypatch, tmp_path):
    asked = []
    monkeypatch.setattr(images, "IMAGE_DIR", tmp_path / "images")
    monkeypatch.setattr(images, "fetch", lambda url: asked.append(url) or photo())
    client.put(f"/coffees/{coffee_ids[0]}", json={"image_url": "https://api.madheadscoffee.com/cdn/1/large.png"})

    for _ in range(2):
        response = client.get(f"/coffees/{coffee_ids[0]}/image")
        assert response.headers["content-type"] == "image/webp"
    assert asked == ["https://api.madheadscoffee.com/cdn/1/original.png"]
    width, height = Image.open(io.BytesIO(response.content)).size
    assert height == 900 and width < 700  # only the bag


def test_photo_without_a_dark_bag_is_whole():
    assert Image.open(io.BytesIO(images.shrink(photo(bag=None)))).size == (900, 900)


@pytest.mark.parametrize("url", ["http://api.madheadscoffee.com/a.png", "https://example.com/a.png", "https://127.0.0.1/a"])
def test_server_does_not_fetch_other_addresses(client, coffee_ids, monkeypatch, url):
    monkeypatch.setattr(images, "fetch", lambda url: pytest.fail("fetched"))
    client.put(f"/coffees/{coffee_ids[0]}", json={"image_url": url})
    response = client.get(f"/coffees/{coffee_ids[0]}/image", follow_redirects=False)
    assert (response.status_code, response.headers["location"]) == (307, url)
