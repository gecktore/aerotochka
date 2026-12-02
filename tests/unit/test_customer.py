"""Юнит-тесты сущности Customer: возраст и вычисляемый ранг."""

from datetime import date, datetime
from uuid import uuid4

import pytest

from app.domain.entities.customer import Customer, current_rank
from app.domain.entities.license import License
from app.domain.enums import FlightRank
from app.domain.errors import CustomerUnderage
from app.infrastructure.clock import MOSCOW_TZ

NOW = datetime(2026, 11, 13, 12, 0, tzinfo=MOSCOW_TZ)


def make_customer(birth_date: date) -> Customer:
    return Customer.create("Иванов Иван", "+79161234567", birth_date, NOW)


def test_age_counts_full_years():
    c = make_customer(date(2008, 11, 14))
    assert c.age_on(date(2026, 11, 13)) == 17
    assert c.age_on(date(2026, 11, 14)) == 18


def test_ensure_adult():
    make_customer(date(2008, 11, 13)).ensure_adult_on(NOW.date())  # ровно 18 — можно
    with pytest.raises(CustomerUnderage):
        make_customer(date(2008, 11, 14)).ensure_adult_on(NOW.date())


def test_change_birth_date_checks_every_license():
    c = make_customer(date(1990, 1, 1))
    lic = License.issue(c.id, FlightRank.ROOKIE, "drl_x", NOW)
    with pytest.raises(CustomerUnderage):
        c.change_birth_date(date(2010, 1, 1), [lic])
    assert c.birth_date == date(1990, 1, 1)  # при ошибке не изменилась

    c.change_birth_date(date(1995, 5, 5), [lic])
    assert c.birth_date == date(1995, 5, 5)


def test_current_rank_uses_only_active_license():
    customer_id = uuid4()
    active = License.issue(customer_id, FlightRank.PILOT, "drl_a", NOW)
    suspended = License.issue(customer_id, FlightRank.ACE, "drl_b", NOW)
    suspended.suspend(NOW.date())

    assert current_rank([active, suspended], NOW.date()) == FlightRank.PILOT
    assert current_rank([suspended], NOW.date()) is None
    assert current_rank([active], date(2030, 1, 1)) is None  # истекла
    assert current_rank([], NOW.date()) is None
