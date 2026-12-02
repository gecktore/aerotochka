"""Интеграционные тесты /customers и /licenses."""

from tests.integration.helpers import API, create_customer, error_code, issue_license


# ---------- покупатели ----------

def test_create_customer_validation(client):
    base = {"full_name": "Петров Пётр", "birth_date": "1990-01-01"}
    assert client.post(f"{API}/customers", json={**base, "phone": "89161234567"}).status_code == 422
    assert client.post(f"{API}/customers", json={**base, "phone": "+7916123456"}).status_code == 422
    assert client.post(f"{API}/customers", json={
        **base, "phone": "+79160000000", "birth_date": "2999-01-01",
    }).status_code == 422
    assert client.post(f"{API}/customers", json={
        **base, "phone": "+79160000000", "rank": "PRO",
    }).status_code == 422


def test_duplicate_phone_and_search(client):
    customer = create_customer(client, phone="+79161234567")
    duplicate = client.post(f"{API}/customers", json={
        "full_name": "Другой", "phone": "+79161234567", "birth_date": "1990-01-01",
    })
    assert error_code(duplicate) == "PHONE_ALREADY_EXISTS"

    found = client.get(f"{API}/customers", params={"phone": "+79161234567"}).json()
    assert found["total"] == 1 and found["items"][0]["id"] == customer["id"]
    nobody = client.get(f"{API}/customers", params={"phone": "+79990000000"}).json()
    assert nobody == {"items": [], "total": 0, "limit": 20, "offset": 0}


def test_rank_is_computed(client, clock):
    customer = create_customer(client)
    assert customer["rank"] is None

    issue_license(client, customer["id"], "PILOT")
    assert client.get(f"{API}/customers/{customer['id']}").json()["rank"] == "PILOT"

    clock.advance(days=400)
    assert client.get(f"{API}/customers/{customer['id']}").json()["rank"] is None


def test_birth_date_change_checks_licenses(client):
    customer = create_customer(client, birth_date="1990-01-01")
    issue_license(client, customer["id"], "ROOKIE")
    url = f"{API}/customers/{customer['id']}"

    assert error_code(client.patch(url, json={"birth_date": "2015-01-01"})) == "CUSTOMER_UNDERAGE"
    assert client.patch(url, json={"birth_date": "1991-02-02"}).json()["birth_date"] == "1991-02-02"
    assert client.patch(url, json={"email": None}).json()["email"] is None


# ---------- лицензии ----------

def test_issue_license(client):
    customer = create_customer(client)
    lic = issue_license(client, customer["id"], "PRO")
    assert lic["status"] == "active"
    assert lic["key"].startswith("drl_") and len(lic["key"]) == 36
    assert lic["issued_at"] == "2026-11-13T12:00:00+03:00"
    assert lic["valid_until"] == "2027-11-13"
    assert lic["revoke_reason"] is None


def test_underage(client):
    customer = create_customer(client, birth_date="2010-01-01")
    response = client.post(f"{API}/licenses", json={"customer_id": customer["id"], "rank": "ROOKIE"})
    assert error_code(response) == "CUSTOMER_UNDERAGE"


def test_upgrade_revokes_old_and_same_rank_is_conflict(client, clock):
    customer = create_customer(client)
    old = issue_license(client, customer["id"], "PILOT")

    same = client.post(f"{API}/licenses", json={"customer_id": customer["id"], "rank": "ROOKIE"})
    assert error_code(same) == "ACTIVE_LICENSE_EXISTS"

    clock.advance(hours=1)  # иначе у старой и новой одинаковый issued_at и порядок случаен
    new = issue_license(client, customer["id"], "ACE")
    old_now = client.get(f"{API}/licenses/{old['id']}").json()
    assert old_now["status"] == "revoked"
    assert old_now["revoke_reason"] == "заменена новой лицензией"
    assert client.get(f"{API}/customers/{customer['id']}").json()["rank"] == "ACE"

    history = client.get(f"{API}/customers/{customer['id']}/licenses").json()
    assert [item["id"] for item in history["items"]] == [new["id"], old["id"]]


def test_daily_limit(client, clock):
    customers = [create_customer(client) for _ in range(4)]
    for c in customers[:3]:
        issue_license(client, c["id"], "ROOKIE")

    response = client.post(f"{API}/licenses", json={"customer_id": customers[3]["id"], "rank": "ROOKIE"})
    assert error_code(response) == "DAILY_LIMIT_REACHED"

    clock.advance(days=1)  # наступили новые сутки по Москве
    issue_license(client, customers[3]["id"], "ROOKIE")


def test_transitions(client):
    customer = create_customer(client)
    lic = issue_license(client, customer["id"])
    url = f"{API}/licenses/{lic['id']}"

    assert error_code(client.post(f"{url}/resume")) == "INVALID_LICENSE_TRANSITION"
    assert client.post(f"{url}/suspend").json()["status"] == "suspended"
    assert client.post(f"{url}/resume").json()["status"] == "active"

    assert client.post(f"{url}/revoke", json={"reason": "  "}).status_code == 422
    assert client.post(f"{url}/revoke", json={}).status_code == 422
    revoked = client.post(f"{url}/revoke", json={"reason": "Нарушение правил полётов"}).json()
    assert revoked["status"] == "revoked"
    assert revoked["revoke_reason"] == "Нарушение правил полётов"
    assert error_code(client.post(f"{url}/revoke", json={"reason": "ещё раз"})) == "INVALID_LICENSE_TRANSITION"


def test_expired_status_and_filter(client, clock):
    customer = create_customer(client)
    lic = issue_license(client, customer["id"])

    clock.advance(days=366)
    assert client.get(f"{API}/licenses/{lic['id']}").json()["status"] == "expired"
    assert client.get(f"{API}/licenses", params={"status": "expired"}).json()["total"] == 1
    assert client.get(f"{API}/licenses", params={"status": "active"}).json()["total"] == 0
    assert error_code(client.post(f"{API}/licenses/{lic['id']}/suspend")) == "INVALID_LICENSE_TRANSITION"

    by_key = client.get(f"{API}/licenses", params={"key": lic["key"]}).json()
    assert by_key["total"] == 1
