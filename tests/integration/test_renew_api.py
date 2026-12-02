"""Интеграционные тесты продления POST /licenses/{id}/renew."""

from tests.integration.helpers import API, create_customer, error_code, issue_license


def renew(client, license_id):
    return client.post(f"{API}/licenses/{license_id}/renew")


def test_renew_in_window(client, clock):
    customer = create_customer(client)
    lic = issue_license(client, customer["id"], "PILOT")  # до 2027-11-13

    assert error_code(renew(client, lic["id"])) == "RENEWAL_TOO_EARLY"

    clock.advance(days=340)  # 2027-10-19: меньше 30 дней до конца
    response = renew(client, lic["id"])
    assert response.status_code == 200
    body = response.json()
    assert body["valid_until"] == "2028-11-13"
    assert body["key"] == lic["key"] and body["rank"] == "PILOT"


def test_renew_expired_and_too_late(client, clock):
    customer = create_customer(client)
    lic = issue_license(client, customer["id"])

    clock.advance(days=400)  # истекла больше 30 дней назад
    assert error_code(renew(client, lic["id"])) == "RENEWAL_PERIOD_EXPIRED"


def test_renew_does_not_use_daily_limit(client, clock):
    customers = [create_customer(client) for _ in range(3)]
    licenses = [issue_license(client, c["id"], "ROOKIE") for c in customers]

    clock.advance(days=370)  # все три истекли 5 дней назад
    for _ in range(3):
        issue_license(client, create_customer(client)["id"], "ROOKIE")  # лимит дня исчерпан
    for lic in licenses:
        assert renew(client, lic["id"]).json()["status"] == "active"


def test_renew_conflicts(client, clock):
    customer = create_customer(client)
    old = issue_license(client, customer["id"], "PILOT")

    clock.advance(days=370)  # старая истекла, выдаём новую
    issue_license(client, customer["id"], "ROOKIE")
    response = renew(client, old["id"])
    assert error_code(response) == "ACTIVE_LICENSE_EXISTS"

    suspended = issue_license(client, create_customer(client)["id"])
    client.post(f"{API}/licenses/{suspended['id']}/suspend")
    assert error_code(renew(client, suspended["id"])) == "INVALID_LICENSE_TRANSITION"

    missing = renew(client, "3f2a9c1e-7b4d-4e0a-9f1c-2b3d4e5f6a7b")
    assert error_code(missing) == "LICENSE_NOT_FOUND"
