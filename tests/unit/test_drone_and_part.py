"""Юнит-тесты сущностей Drone и Part."""

from datetime import datetime
from uuid import uuid4

import pytest

from app.domain.entities.drone import Drone
from app.domain.entities.license import License
from app.domain.entities.part import Part
from app.domain.enums import DronePurpose, DroneStatus, FlightRank
from app.domain.errors import (
    DroneNotAvailable,
    DroneSold,
    InvalidDroneStatus,
    LicenseExpired,
    LicenseRankTooLow,
    LicenseSuspended,
    NoLicense,
    PartAlreadyAttached,
    PartPurposeMismatch,
)
from app.infrastructure.clock import MOSCOW_TZ

NOW = datetime(2026, 11, 13, 12, 0, tzinfo=MOSCOW_TZ)


def make_drone(rank=FlightRank.PRO, purpose=DronePurpose.FPV) -> Drone:
    return Drone.create(
        sku=f"SKU-{uuid4().hex[:6]}", name="Дрон", manufacturer="DJI",
        purpose=purpose, rank=rank, weight_g=500, max_flight_time_min=20,
        max_range_m=1000, price=100_000, now=NOW,
    )


def make_license(rank=FlightRank.PRO) -> License:
    return License.issue(uuid4(), rank, "drl_test", NOW)


# ---------- продажа ----------

def test_sell_fills_sold_fields_and_freezes_price():
    drone, lic = make_drone(), make_license()
    customer_id = uuid4()
    drone.sell(customer_id, lic, NOW)
    drone.price = 1  # изменение цены после продажи не трогает sold_price
    assert drone.status == DroneStatus.SOLD
    assert drone.customer_id == customer_id
    assert drone.sold_at == NOW
    assert drone.sold_price == 100_000
    assert drone.sold_license_id == lic.id


def test_higher_rank_license_can_buy_lower_rank_drone():
    make_drone(rank=FlightRank.ROOKIE).sell(uuid4(), make_license(FlightRank.ACE), NOW)


def test_sell_checks_in_order():
    drone = make_drone()
    with pytest.raises(NoLicense):
        drone.sell(uuid4(), None, NOW)

    revoked = make_license()
    revoked.revoke("причина", NOW.date())
    with pytest.raises(NoLicense):
        drone.sell(uuid4(), revoked, NOW)

    suspended = make_license()
    suspended.suspend(NOW.date())
    with pytest.raises(LicenseSuspended):
        drone.sell(uuid4(), suspended, NOW)

    with pytest.raises(LicenseExpired):
        drone.sell(uuid4(), make_license(), NOW.replace(year=2028))

    with pytest.raises(LicenseRankTooLow) as err:
        drone.sell(uuid4(), make_license(FlightRank.PILOT), NOW)
    assert "PRO" in err.value.message and "PILOT" in err.value.message


def test_cannot_sell_withdrawn_drone():
    drone = make_drone()
    drone.update({"status": DroneStatus.WITHDRAWN}, NOW)
    with pytest.raises(DroneNotAvailable):
        drone.sell(uuid4(), make_license(), NOW)


# ---------- изменение ----------

def test_cannot_set_sold_status_manually():
    with pytest.raises(InvalidDroneStatus):
        make_drone().update({"status": DroneStatus.SOLD}, NOW)


def test_sold_drone_is_frozen():
    drone = make_drone()
    drone.sell(uuid4(), make_license(), NOW)
    with pytest.raises(DroneSold):
        drone.update({"price": 1}, NOW)


def test_update_reports_purpose_change():
    drone = make_drone()
    assert drone.update({"purpose": DronePurpose.CAMERA}, NOW) is True
    assert drone.update({"price": 5}, NOW) is False


# ---------- запчасти ----------

def test_part_attach_requires_same_purpose():
    part = Part.create("Пропеллеры", DronePurpose.CAMERA, 500, NOW)
    with pytest.raises(PartPurposeMismatch):
        part.attach_to(make_drone(purpose=DronePurpose.FPV))


def test_part_cannot_move_between_drones_directly():
    first, second = make_drone(), make_drone()
    part = Part.create("Пропеллеры", DronePurpose.FPV, 500, NOW, first)
    with pytest.raises(PartAlreadyAttached):
        part.attach_to(second)
    part.detach()
    part.attach_to(second)
    assert part.drone_id == second.id


def test_attached_part_purpose_must_match_drone():
    drone = make_drone()
    part = Part.create("Пропеллеры", DronePurpose.FPV, 500, NOW, drone)
    with pytest.raises(PartPurposeMismatch):
        part.change_purpose(DronePurpose.AGRO, drone)
    part.change_purpose(DronePurpose.AGRO, None)  # свободной запчасти можно
    assert part.purpose == DronePurpose.AGRO
