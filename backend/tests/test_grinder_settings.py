def _create_coffee(client):
    rid = client.post("/roasteries/", json={"name": "Test Roastery"}).json()["id"]
    resp = client.post("/coffees/", json={"name": "Test Coffee", "roastery_id": rid})
    return resp.json()["id"]


def _get_defaults(client):
    grinders = client.get("/grinders/").json()
    setups = client.get("/brew-setups/").json()
    grinder_id = grinders[0]["id"] if grinders else client.post("/grinders/", json={"manufacturer": "Test"}).json()["id"]
    setup_id = setups[0]["id"] if setups else client.post("/brew-setups/", json={"method_type": "espresso", "manufacturer": "Test"}).json()["id"]
    return grinder_id, setup_id


def test_create_grinder_setting(client):
    coffee_id = _create_coffee(client)
    grinder_id, setup_id = _get_defaults(client)

    resp = client.post(f"/coffees/{coffee_id}/settings/", json={
        "grinder_id": grinder_id,
        "brew_setup_id": setup_id,
        "setting": 12.5,
        "notes": "Good for medium extraction",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["setting"] == 12.5
    assert data["grinder"]["manufacturer"] == "Test"
    assert data["brew_setup"]["method_type"] == "espresso"


def test_create_setting_without_notes(client):
    coffee_id = _create_coffee(client)
    grinder_id, setup_id = _get_defaults(client)

    resp = client.post(f"/coffees/{coffee_id}/settings/", json={
        "grinder_id": grinder_id,
        "brew_setup_id": setup_id,
        "setting": 10,
    })
    assert resp.status_code == 201
    assert resp.json()["notes"] is None


def test_deleted_setting_comes_back_with_its_date(client):
    coffee_id = _create_coffee(client)
    grinder_id, setup_id = _get_defaults(client)
    url = f"/coffees/{coffee_id}/settings/"
    data = {"grinder_id": grinder_id, "brew_setup_id": setup_id, "setting": 10}
    assert client.post(url, json=data).json()["created_at"]
    for moment in ("2026-01-10T08:00:00", None):
        assert client.post(url, json={**data, "created_at": moment}).json()["created_at"] == moment


def test_list_grinder_settings(client):
    coffee_id = _create_coffee(client)
    grinder_id, setup_id = _get_defaults(client)

    client.post(f"/coffees/{coffee_id}/settings/", json={
        "grinder_id": grinder_id, "brew_setup_id": setup_id, "setting": 10,
    })

    resp = client.get(f"/coffees/{coffee_id}/settings/")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


def test_delete_grinder_setting(client):
    coffee_id = _create_coffee(client)
    grinder_id, setup_id = _get_defaults(client)

    create = client.post(f"/coffees/{coffee_id}/settings/", json={
        "grinder_id": grinder_id, "brew_setup_id": setup_id, "setting": 10,
    })
    setting_id = create.json()["id"]

    resp = client.delete(f"/coffees/{coffee_id}/settings/{setting_id}")
    assert resp.status_code == 204

    resp = client.get(f"/coffees/{coffee_id}/settings/")
    assert len(resp.json()) == 0


def test_setting_for_nonexistent_coffee(client):
    resp = client.get("/coffees/999/settings/")
    assert resp.status_code == 404
