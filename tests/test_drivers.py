def test_health(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_create_driver(client, fake_task):
    response = client.post("/drivers", json={"name": "Sam", "phone": "07700900000"})
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Sam"
    assert body["is_active"] is True
    assert body["welcome_sent_at"] is None
    assert fake_task.calls == [(body["id"],)]  # .delay(id) was called exactly once


def test_create_driver_name_too_short(client, fake_task):
    response = client.post("/drivers", json={"name": "A"})
    assert response.status_code == 422  # Pydantic min_length=2
    assert fake_task.calls == []  # no SMS for a failed create


def test_get_driver_not_found(client):
    response = client.get("/drivers/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Driver not found"


def test_update_driver_only_changes_sent_fields(client):
    driver_id = client.post("/drivers", json={"name": "Sam", "phone": "111"}).json()["id"]
    response = client.put(f"/drivers/{driver_id}", json={"name": "Samuel"})
    assert response.status_code == 200
    assert response.json()["name"] == "Samuel"
    assert response.json()["phone"] == "111"  # not sent → unchanged


def test_soft_delete_and_restore(client):
    driver_id = client.post("/drivers", json={"name": "Sam"}).json()["id"]

    assert client.delete(f"/drivers/{driver_id}").status_code == 204
    assert client.get(f"/drivers/{driver_id}").status_code == 404
    assert client.get("/drivers").json() == []

    response = client.post(f"/drivers/{driver_id}/restore")
    assert response.status_code == 200
    assert client.get(f"/drivers/{driver_id}").status_code == 200


def test_list_is_cached_and_cleared_on_create(client, fake_redis):
    client.post("/drivers", json={"name": "Sam"})
    client.get("/drivers")
    assert len(fake_redis.store) == 1  # list was cached

    client.post("/drivers", json={"name": "Priya"})
    assert fake_redis.store == {}  # cache wiped by the create

    names = [d["name"] for d in client.get("/drivers").json()]
    assert names == ["Sam", "Priya"]  # fresh data, Priya included
