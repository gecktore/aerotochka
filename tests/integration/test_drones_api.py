"""Интеграционные тесты /drones: HTTP → use case → SQLite и обратно."""

from tests.integration.helpers import API, create_customer, create_drone, error_code, issue_license


def test_create_and_get_drone(client):
    drone = create_drone(client)
    assert drone["status"] == "in_stock"
    assert drone["customer_id"] is None
    assert drone["created_at"].endswith("+03:00")

    response = client.get(f"{API}/drones/{drone['id']}")
    assert response.status_code == 200
    assert response.json() == drone


def test_create_validation(client):
    base = {
        "sku": "X", "name": "n", "manufacturer": "m", "purpose": "fpv", "rank": "PRO",
        "weight_g": 1, "max_flight_time_min": 1, "max_range_m": 1, "price": 1,
    }
    assert client.post(f"{API}/drones", json={**base, "price": 0}).status_code == 422
    assert client.post(f"{API}/drones", json={**base, "price": "100"}).status_code == 422
    assert client.post(f"{API}/drones", json={**base, "status": "sold"}).status_code == 422
    assert client.post(f"{API}/drones", json={**base, "id": "x"}).status_code == 422


def test_duplicate_sku(client):
    create_drone(client, sku="DUP-1")
    response = client.post(f"{API}/drones", json={
        "sku": "DUP-1", "name": "n", "manufacturer": "m", "purpose": "fpv", "rank": "PRO",
        "weight_g": 1, "max_flight_time_min": 1, "max_range_m": 1, "price": 1,
    })
    assert response.status_code == 409
    assert error_code(response) == "SKU_ALREADY_EXISTS"


def test_not_found_format(client):
    response = client.get(f"{API}/drones/3f2a9c1e-7b4d-4e0a-9f1c-2b3d4e5f6a7b")
    assert response.status_code == 404
    assert response.json() == {"detail": {"code": "DRONE_NOT_FOUND", "message": "Дрон не найден"}}


def test_list_filters_and_pagination(client, clock):
    # Часы в тестах стоят на месте — двигаем их, чтобы у дронов было разное created_at.
    create_drone(client, purpose="fpv", rank="ROOKIE", price=1000, manufacturer="DJI")
    clock.advance(minutes=1)
    create_drone(client, purpose="fpv", rank="ACE", price=2000, manufacturer="dji")
    clock.advance(minutes=1)
    newest = create_drone(client, purpose="agro", rank="PRO", price=3000, manufacturer="Autel")

    page = client.get(f"{API}/drones", params={"limit": 2}).json()
    assert page["total"] == 3 and page["limit"] == 2 and page["offset"] == 0
    assert page["items"][0]["id"] == newest["id"]  # новые сверху

    def total(**params):
        return client.get(f"{API}/drones", params=params).json()["total"]

    assert total(purpose="fpv") == 2
    assert total(max_rank="PRO") == 2
    assert total(rank="ACE") == 1
    assert total(manufacturer="DJI") == 2  # без учёта регистра
    assert total(min_price=2000, max_price=3000) == 2
    assert client.get(f"{API}/drones", params={"min_price": 5, "max_price": 1}).status_code == 422
    assert client.get(f"{API}/drones", params={"limit": 101}).status_code == 422


def test_patch_rules(client):
    drone = create_drone(client)
    url = f"{API}/drones/{drone['id']}"

    response = client.patch(url, json={"price": 7_999_000, "status": "withdrawn"})
    assert response.status_code == 200
    assert response.json()["price"] == 7_999_000
    assert response.json()["status"] == "withdrawn"

    assert error_code(client.patch(url, json={"status": "sold"})) == "INVALID_DRONE_STATUS"
    assert client.patch(url, json={"price": None}).status_code == 422
    assert client.patch(url, json={"customer_id": None}).status_code == 422


def test_purpose_change_detaches_parts(client):
    drone = create_drone(client, purpose="fpv")
    part = client.post(f"{API}/parts", json={
        "name": "Пропеллеры", "purpose": "fpv", "price": 59000, "drone_id": drone["id"],
    }).json()

    client.patch(f"{API}/drones/{drone['id']}", json={"purpose": "inspection"})

    assert client.get(f"{API}/parts/{part['id']}").json()["drone_id"] is None
    assert client.get(f"{API}/drones/{drone['id']}/parts").json()["total"] == 0


def test_purchase_success(client):
    drone = create_drone(client, rank="PRO", price=500_000)
    customer = create_customer(client)
    lic = issue_license(client, customer["id"], "PRO")

    response = client.post(f"{API}/drones/{drone['id']}/purchase", json={"customer_id": customer["id"]})
    assert response.status_code == 200
    sold = response.json()
    assert sold["status"] == "sold"
    assert sold["customer_id"] == customer["id"]
    assert sold["sold_price"] == 500_000
    assert sold["sold_license_id"] == lic["id"]
    assert sold["sold_at"] is not None

    # проданный дрон не меняется и не покупается повторно
    assert error_code(client.patch(f"{API}/drones/{drone['id']}", json={"price": 1})) == "DRONE_SOLD"
    again = client.post(f"{API}/drones/{drone['id']}/purchase", json={"customer_id": customer["id"]})
    assert error_code(again) == "DRONE_NOT_AVAILABLE"

    owned = client.get(f"{API}/drones", params={"customer_id": customer["id"]}).json()
    assert owned["total"] == 1


def test_purchase_license_errors(client, clock):
    drone = create_drone(client, rank="PRO")
    customer = create_customer(client)
    url = f"{API}/drones/{drone['id']}/purchase"
    body = {"customer_id": customer["id"]}

    assert error_code(client.post(url, json=body)) == "NO_LICENSE"

    lic = issue_license(client, customer["id"], "PILOT")
    response = client.post(url, json=body)
    assert error_code(response) == "LICENSE_RANK_TOO_LOW"
    assert response.json()["detail"]["message"] == (
        "Для дрона ранга PRO нужна лицензия ранга PRO или выше, у покупателя — PILOT"
    )

    client.post(f"{API}/licenses/{lic['id']}/suspend")
    assert error_code(client.post(url, json=body)) == "LICENSE_SUSPENDED"

    clock.advance(days=400)
    assert error_code(client.post(url, json=body)) == "LICENSE_EXPIRED"


def test_purchase_not_found(client):
    drone = create_drone(client)
    response = client.post(
        f"{API}/drones/{drone['id']}/purchase",
        json={"customer_id": "3f2a9c1e-7b4d-4e0a-9f1c-2b3d4e5f6a7b"},
    )
    assert error_code(response) == "CUSTOMER_NOT_FOUND"
