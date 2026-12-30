from datetime import datetime, timezone

import pytest

from app import images
from app.database import get_db
from app.demo import BAGS, IMAGE_HOST, fill
from app.main import app


@pytest.mark.parametrize(("language", "person"), [("en", "Daryna"), ("uk", "Дарина")])
def test_a_believable_household(client, monkeypatch, tmp_path, language, person):
    monkeypatch.setattr(images, "IMAGE_DIR", tmp_path)
    monkeypatch.setattr(images, "HOSTS", {IMAGE_HOST})
    monkeypatch.setattr(images, "fetch", lambda url: pytest.fail("fetched"))
    fill(next(app.dependency_overrides[get_db]()), language, datetime.now(timezone.utc), tmp_path)

    coffees = client.get("/coffees/").json()
    assert len(coffees) == len(BAGS)
    assert person in {t["name"] for t in client.get("/tasters/").json()}
    [grinder] = client.get("/grinders/").json()
    [cleaning] = grinder["cleanings"]
    both_sides = 0
    for coffee, bag in zip(sorted(coffees, key=lambda c: c["id"]), BAGS, strict=True):
        assert {d["name"] for d in coffee["roastery_descriptors"]} == set(bag.flavours)
        assert client.get(f"/coffees/{coffee['id']}/image", follow_redirects=False).status_code == 200
        assert coffee["in_stock"] or not coffee["opened_at"]
        dates = [s["created_at"] for s in coffee["grinder_settings"]]
        assert dates == sorted(dates)
        both_sides += bool(dates) and dates[0] < cleaning["cleaned_at"] < dates[-1]
    assert sum(bool(c["opened_at"]) for c in coffees) == 3
    # Otherwise the shift of the scale would not be known.
    assert both_sides == 1
