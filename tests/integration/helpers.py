"""Помощники для интеграционных тестов: создать объект через API одной строкой."""

from itertools import count

from fastapi.testclient import TestClient

API = "/api/v1"
_seq = count(1)


def create_drone(client: TestClient, **overrides) -> dict:
    body = {
        "sku": f"SKU-{next(_seq):04d}",
        "name": "DJI Mini 4 Pro",
        "manufacturer": "DJI",
        "purpose": "camera",
        "rank": "PILOT",
        "weight_g": 249,
        "max_flight_time_min": 34,
        "max_range_m": 20000,
        "has_camera": True,
        "price": 8_999_000,
        **overrides,
    }
    response = client.post(f"{API}/drones", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def create_customer(client: TestClient, **overrides) -> dict:
    body = {
        "full_name": "Иванов Иван Иванович",
        "phone": f"+7916{next(_seq):07d}",
        "email": "ivanov@example.com",
        "birth_date": "1995-04-12",
        **overrides,
    }
    response = client.post(f"{API}/customers", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def issue_license(client: TestClient, customer_id: str, rank: str = "PRO") -> dict:
    response = client.post(f"{API}/licenses", json={"customer_id": customer_id, "rank": rank})
    assert response.status_code == 201, response.text
    return response.json()


def error_code(response) -> str:
    return response.json()["detail"]["code"]
