"""Интеграционные тесты /parts."""

from tests.integration.helpers import API, create_drone, error_code


def create_part(client, **overrides) -> dict:
    body = {"name": "Пропеллеры 6030", "purpose": "fpv", "price": 59000, **overrides}
    response = client.post(f"{API}/parts", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def test_create_free_and_attached(client):
    drone = create_drone(client, purpose="fpv")
    free = create_part(client)
    attached = create_part(client, drone_id=drone["id"])
    assert free["drone_id"] is None
    assert attached["drone_id"] == drone["id"]

    mismatch = client.post(f"{API}/parts", json={
        "name": "x", "purpose": "agro", "price": 1, "drone_id": drone["id"],
    })
    assert error_code(mismatch) == "PART_PURPOSE_MISMATCH"

    missing = client.post(f"{API}/parts", json={
        "name": "x", "purpose": "fpv", "price": 1,
        "drone_id": "3f2a9c1e-7b4d-4e0a-9f1c-2b3d4e5f6a7b",
    })
    assert error_code(missing) == "DRONE_NOT_FOUND"


def test_attach_detach_and_move(client):
    first = create_drone(client, purpose="fpv")
    second = create_drone(client, purpose="fpv")
    part = create_part(client)
    url = f"{API}/parts/{part['id']}"

    assert client.patch(url, json={"drone_id": first["id"]}).json()["drone_id"] == first["id"]
    assert error_code(client.patch(url, json={"drone_id": second["id"]})) == "PART_ALREADY_ATTACHED"
    assert client.patch(url, json={"drone_id": None}).json()["drone_id"] is None
    assert client.patch(url, json={"drone_id": second["id"]}).json()["drone_id"] == second["id"]


def test_purpose_change_of_attached_part(client):
    drone = create_drone(client, purpose="fpv")
    part = create_part(client, drone_id=drone["id"])
    url = f"{API}/parts/{part['id']}"

    assert error_code(client.patch(url, json={"purpose": "agro"})) == "PART_PURPOSE_MISMATCH"
    # отвязать и сменить тип одним запросом — можно
    response = client.patch(url, json={"purpose": "agro", "drone_id": None})
    assert response.status_code == 200
    assert response.json()["purpose"] == "agro"


def test_list_filters(client):
    drone = create_drone(client, purpose="fpv")
    create_part(client, drone_id=drone["id"])
    create_part(client)
    create_part(client, purpose="agro")

    def total(**params):
        return client.get(f"{API}/parts", params=params).json()["total"]

    assert total() == 3
    assert total(attached=True) == 1
    assert total(attached=False) == 2
    assert total(purpose="agro") == 1


def test_list_newest_first(client, clock):
    first = create_part(client, name="Б — создана первой")
    clock.advance(minutes=1)
    second = create_part(client, name="А — создана второй")

    items = client.get(f"{API}/parts").json()["items"]
    assert [p["id"] for p in items] == [second["id"], first["id"]]
    assert "created_at" not in items[0]  # служебное поле наружу не отдаётся


def test_delete(client):
    part = create_part(client)
    response = client.delete(f"{API}/parts/{part['id']}")
    assert response.status_code == 204
    assert response.content == b""
    assert error_code(client.delete(f"{API}/parts/{part['id']}")) == "PART_NOT_FOUND"
