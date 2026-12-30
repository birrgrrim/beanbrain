def test_create_grinder(client):
    resp = client.post("/grinders/", json={
        "manufacturer": "Niche Zero",
        "model": "NZ",
        "kind": "auto",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["manufacturer"] == "Niche Zero"
    assert data["kind"] == "auto"


def test_create_manual_grinder(client):
    resp = client.post("/grinders/", json={
        "manufacturer": "1Zpresso K-Max",
        "kind": "manual",
    })
    assert resp.status_code == 201
    assert resp.json()["kind"] == "manual"



def test_update_grinder(client):
    client.post("/grinders/", json={"manufacturer": "Original"})
    grinders = client.get("/grinders/").json()
    gid = grinders[0]["id"]

    resp = client.put(f"/grinders/{gid}", json={"manufacturer": "Renamed"})
    assert resp.status_code == 200
    assert resp.json()["manufacturer"] == "Renamed"



def test_update_grinder_not_found(client):
    resp = client.put("/grinders/999", json={"manufacturer": "Ghost"})
    assert resp.status_code == 404


def test_delete_grinder(client):
    create = client.post("/grinders/", json={"manufacturer": "Temporary"})
    gid = create.json()["id"]

    resp = client.delete(f"/grinders/{gid}")
    assert resp.status_code == 204

    grinders = client.get("/grinders/").json()
    assert not any(g["id"] == gid for g in grinders)


def test_delete_grinder_not_found(client):
    resp = client.delete("/grinders/999")
    assert resp.status_code == 404


def test_cleanings(client):
    grinder = client.post("/grinders/", json={"manufacturer": "Test"}).json()
    assert grinder["cleanings"] == []
    url = f"/grinders/{grinder['id']}/cleanings"
    today = client.post(url, json={"shift": -3}).json()
    # Midnight in Kyiv is still the day before in UTC.
    earlier = client.post(url, json={"cleaned_at": "2026-01-10T00:00:00+02:00"}).json()
    assert (earlier["cleaned_at"], earlier["shift"]) == ("2026-01-09T22:00:00", None)
    assert client.post(url, json={"cleaned_at": "2999-01-01T00:00:00Z"}).status_code == 422
    assert client.post("/grinders/999/cleanings", json={}).status_code == 404
    [grinder] = client.get("/grinders/").json()
    assert [(c["id"], c["shift"]) for c in grinder["cleanings"]] == [(earlier["id"], None), (today["id"], -3)]
    assert client.delete(f"/grinders/999/cleanings/{today['id']}").status_code == 404
    assert client.delete(f"{url}/{today['id']}").status_code == 204
    # The cleanings go with the grinder.
    assert client.delete(f"/grinders/{grinder['id']}").status_code == 204
    assert client.delete(f"{url}/{earlier['id']}").status_code == 404
