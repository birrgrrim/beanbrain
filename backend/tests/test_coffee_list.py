"""Tests for the coffee list."""


def test_filter_by_descriptor(client):
    rid = client.post("/roasteries/", json={"name": "R"}).json()["id"]
    descriptors = client.get("/descriptors/").json()
    choc_id = next(d["id"] for d in descriptors if d["name"] == "Chocolate")
    berry_id = next(d["id"] for d in descriptors if d["name"] == "Berry")

    # Coffee with chocolate
    client.post("/coffees/", json={
        "name": "Choco Coffee",
        "roastery_id": rid,
        "roastery_descriptor_ids": [choc_id],
    })
    # Coffee with berry
    client.post("/coffees/", json={
        "name": "Berry Coffee",
        "roastery_id": rid,
        "roastery_descriptor_ids": [berry_id],
    })

    resp = client.get("/coffees/", params={"descriptor_id": choc_id})
    coffees = resp.json()
    assert len(coffees) == 1
    assert coffees[0]["name"] == "Choco Coffee"
