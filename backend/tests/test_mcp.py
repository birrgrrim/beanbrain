"""MCP is spoken over plain HTTP, so that the endpoint is tested as it is served."""

from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy.orm import sessionmaker

from app import mcp_server
from app.database import get_db
from app.main import app
from app.schemas import ScrapeResult

HEADERS = {"Accept": "application/json, text/event-stream"}


def bean(name, slug, roast="Filter", **more):
    return ScrapeResult(
        name=name,
        roastery="MadHeads",
        origin="KENYA",
        roast_level=roast,
        roastery_url=f"https://madheadscoffee.com/p/{slug}",
        image_url=f"https://api.madheadscoffee.com/cdn/{name}/large.png",
        flavor_descriptors={"en": ["Peach"], "uk": ["Персик"]},
        price=500,
        **more,
    )


SHOP = [bean("One", "one-1"), bean("One", "one-2", "Espresso"), bean("Two", "two-1")]


class Assistant:
    def __init__(self, client):
        self.client = client

    def request(self, method, params, **headers):
        return self.client.post(
            "http://testserver/mcp",
            headers={**HEADERS, **headers},
            json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
        )

    def raw(self, tool, **arguments):
        return self.request("tools/call", {"name": tool, "arguments": arguments}).json()["result"]

    def call(self, tool, **arguments):
        result = self.raw(tool, **arguments)
        assert not result.get("isError"), result
        content = result["structuredContent"]
        return content["result"] if set(content) == {"result"} else content

    def error(self, tool, **arguments):
        result = self.raw(tool, **arguments)
        assert result["isError"], result
        return result["content"][0]["text"]


@pytest.fixture()
def assistant(client, monkeypatch):
    engine = next(app.dependency_overrides[get_db]()).get_bind()
    monkeypatch.setattr(mcp_server, "SessionLocal", sessionmaker(bind=engine))
    client.post("/tasters/", json={"name": "Alex"})
    client.post("/tasters/", json={"name": "Kate"})
    client.post("/grinders/", json={"manufacturer": "Mill", "model": "A", "range_max": 90})
    client.post("/brew-setups/", json={"method_type": "espresso", "manufacturer": "Machine"})

    async def scrape(url):
        found = next((b for b in SHOP if b.roastery_url == url), None)
        if found is None:
            raise ValueError("Product page not found")
        return found

    with (
        patch.object(mcp_server, "catalogue", AsyncMock(return_value=SHOP)),
        patch.object(mcp_server, "scrape_url", scrape),
        patch("app.routers.coffees.scrape_url", scrape),
    ):
        yield Assistant(client)


def test_tools_are_described(assistant):
    tools = assistant.request("tools/list", {}).json()["result"]["tools"]
    assert all(tool["description"] for tool in tools)
    assert not [tool["name"] for tool in tools if "delete" in tool["name"] or "remove" in tool["name"]]


def test_life_of_a_bag(assistant):
    coffee = assistant.call("add_coffee", url=SHOP[0].roastery_url)
    assert (coffee["at_home"], coffee["is_open"], coffee["flavours"]) == (True, False, ["Peach"])
    coffee_id = coffee["id"]
    assert assistant.call("open_bag", coffee_id=coffee_id)["is_open"]
    assistant.call("set_grind", coffee_id=coffee_id, setting=18)
    grinds = assistant.call("set_grind", coffee_id=coffee_id, setting=17.5)["grinds"]
    assert grinds == [
        {"grinder": "Mill A", "brew_setup": "espresso: Machine", "setting": 17.5, "earlier": [18.0]}
    ]
    assistant.call("finish_bag", coffee_id=coffee_id)
    assistant.call("rate_coffee", coffee_id=coffee_id, person="kate", rating=6, comment="Too sour")
    assistant.call("rate_coffee", coffee_id=coffee_id, person="Kate", rating=7)
    [coffee] = assistant.call("list_coffees")
    assert coffee["ratings"][0]["rating"] == 7
    assert coffee["ratings"][0]["comment"] == "Too sour"
    assert assistant.call("list_coffees", at_home=True) == []


def test_another_link_to_the_same_bag(assistant, client):
    """The shop has a link for each weight and grind. Another roast is another coffee."""
    first = assistant.call("add_coffee", url=SHOP[0].roastery_url)
    same = bean("One", "one-9")
    with patch("app.routers.coffees.scrape_url", AsyncMock(return_value=same)):
        assert assistant.call("add_coffee", url=same.roastery_url)["id"] == first["id"]
    assert assistant.call("add_coffee", url=SHOP[1].roastery_url)["id"] != first["id"]


def test_coffee_by_hand(assistant):
    details = {"name": "Home Blend", "roastery": "Somebody", "origin": "Kenya", "flavours": ["Yuzu"]}
    coffee = assistant.call("add_coffee", **details)
    assert (coffee["origin"], coffee["flavours"], coffee["at_home"]) == ("Kenya", ["Yuzu"], True)
    assert "already" in assistant.error("add_coffee", **details)
    assert "Unknown country" in assistant.error("add_coffee", name="B", roastery="S", origin="Narnia")
    assert "url" in assistant.error("add_coffee", name="B")
    changed = assistant.call("update_coffee", coffee_id=coffee["id"], notes="Gift")
    assert (changed["notes"], changed["process"], changed["at_home"]) == ("Gift", None, True)


def test_mistakes_are_explained(assistant, client):
    coffee_id = assistant.call("add_coffee", url=SHOP[0].roastery_url)["id"]
    assert "from 0" in assistant.error("set_grind", coffee_id=coffee_id, setting=91)
    assert "Alex; Kate" in assistant.error("rate_coffee", coffee_id=coffee_id, person="Sam", rating=5)
    assert "not found" in assistant.error("open_bag", coffee_id=999)
    assert "not found" in assistant.error("set_grind", coffee_id=999, setting=5)
    client.post("/grinders/", json={"manufacturer": "Mill", "model": "B"})
    assert "Which grinder" in assistant.error("set_grind", coffee_id=coffee_id, setting=5)
    assistant.call("set_grind", coffee_id=coffee_id, setting=5, grinder="mill b")


def test_shop(assistant):
    coffee_id = assistant.call("add_coffee", url=SHOP[0].roastery_url)["id"]
    shop = assistant.call("shop_catalogue")
    assert [c["coffee_id"] for c in shop] == [coffee_id, None, None]
    new = assistant.call("shop_catalogue", roast="Filter", only_new=True)
    assert [c["name"] for c in new] == ["Two"]


def test_suggestion_waits_for_the_owner(assistant, client):
    assistant.call("suggest_coffee", url=SHOP[2].roastery_url, reason="Peach again")
    assistant.call("suggest_coffee", url=SHOP[2].roastery_url, reason="Like the last one")
    assert assistant.call("list_coffees") == []
    [suggestion] = client.get("/suggestions/").json()
    assert (suggestion["reason"], suggestion["coffee"]["name"]) == ("Like the last one", "Two")
    coffee = client.post(f"/suggestions/{suggestion['id']}/bought").json()
    assert (coffee["name"], coffee["in_stock"]) == ("Two", True)
    assert client.get("/suggestions/").json() == []

    one = assistant.call("suggest_coffee", url=SHOP[0].roastery_url, reason="Try")
    assistant.call("withdraw_suggestion", suggestion_id=one["id"])
    two = assistant.call("suggest_coffee", url=SHOP[0].roastery_url, reason="Try")
    assert client.delete(f"/suggestions/{two['id']}").status_code == 204
    assert assistant.call("list_suggestions") == []


def test_other_web_pages_are_refused(assistant):
    assert assistant.request("tools/list", {}, Origin="https://example.com").status_code == 403
    assert assistant.request("tools/list", {}, Origin="http://testserver").status_code == 200
