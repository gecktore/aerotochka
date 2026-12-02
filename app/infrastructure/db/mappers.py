"""Мапперы: доменная сущность ⇄ ORM-модель.

*_to_entity(model)        — из строки таблицы собрать сущность;
*_to_model(entity, model) — переписать поля сущности в модель
                            (model=None → создать новую модель).

Здесь же перевод времени: в базе UTC без пояса, в домене — московское время.
"""

from datetime import datetime, timezone

from app.domain.entities.customer import Customer
from app.domain.entities.drone import Drone
from app.domain.entities.license import License
from app.domain.entities.part import Part
from app.infrastructure.clock import MOSCOW_TZ
from app.infrastructure.db.models import CustomerModel, DroneModel, LicenseModel, PartModel


# ---------- время ----------

def to_db_datetime(value: datetime) -> datetime:
    """Московское (любое aware) время → UTC без tzinfo для записи в базу."""
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def from_db_datetime(value: datetime) -> datetime:
    """UTC без tzinfo из базы → московское время с поясом."""
    return value.replace(tzinfo=timezone.utc).astimezone(MOSCOW_TZ)


def _opt_to_db(value: datetime | None) -> datetime | None:
    return to_db_datetime(value) if value is not None else None


def _opt_from_db(value: datetime | None) -> datetime | None:
    return from_db_datetime(value) if value is not None else None


# ---------- Drone ----------

def drone_to_entity(m: DroneModel) -> Drone:
    return Drone(
        id=m.id, sku=m.sku, name=m.name, manufacturer=m.manufacturer,
        purpose=m.purpose, rank=m.rank, weight_g=m.weight_g,
        max_flight_time_min=m.max_flight_time_min, max_range_m=m.max_range_m,
        has_camera=m.has_camera, price=m.price, status=m.status,
        created_at=from_db_datetime(m.created_at),
        updated_at=from_db_datetime(m.updated_at),
        customer_id=m.customer_id,
        sold_at=_opt_from_db(m.sold_at),
        sold_price=m.sold_price,
        sold_license_id=m.sold_license_id,
    )


def drone_to_model(e: Drone, m: DroneModel | None = None) -> DroneModel:
    m = m or DroneModel(id=e.id)
    m.sku = e.sku
    m.name = e.name
    m.manufacturer = e.manufacturer
    m.purpose = e.purpose
    m.rank = e.rank
    m.weight_g = e.weight_g
    m.max_flight_time_min = e.max_flight_time_min
    m.max_range_m = e.max_range_m
    m.has_camera = e.has_camera
    m.price = e.price
    m.status = e.status
    m.customer_id = e.customer_id
    m.sold_at = _opt_to_db(e.sold_at)
    m.sold_price = e.sold_price
    m.sold_license_id = e.sold_license_id
    m.created_at = to_db_datetime(e.created_at)
    m.updated_at = to_db_datetime(e.updated_at)
    return m


# ---------- Part ----------

def part_to_entity(m: PartModel) -> Part:
    return Part(
        id=m.id, name=m.name, purpose=m.purpose, price=m.price, drone_id=m.drone_id,
        created_at=from_db_datetime(m.created_at),
    )


def part_to_model(e: Part, m: PartModel | None = None) -> PartModel:
    m = m or PartModel(id=e.id)
    m.name = e.name
    m.purpose = e.purpose
    m.price = e.price
    m.drone_id = e.drone_id
    m.created_at = to_db_datetime(e.created_at)
    return m


# ---------- Customer ----------

def customer_to_entity(m: CustomerModel) -> Customer:
    return Customer(
        id=m.id, full_name=m.full_name, phone=m.phone, email=m.email,
        birth_date=m.birth_date, created_at=from_db_datetime(m.created_at),
    )


def customer_to_model(e: Customer, m: CustomerModel | None = None) -> CustomerModel:
    m = m or CustomerModel(id=e.id)
    m.full_name = e.full_name
    m.phone = e.phone
    m.email = e.email
    m.birth_date = e.birth_date
    m.created_at = to_db_datetime(e.created_at)
    return m


# ---------- License ----------

def license_to_entity(m: LicenseModel) -> License:
    return License(
        id=m.id, key=m.key, customer_id=m.customer_id, rank=m.rank, status=m.status,
        issued_at=from_db_datetime(m.issued_at), valid_until=m.valid_until,
        revoke_reason=m.revoke_reason,
    )


def license_to_model(e: License, m: LicenseModel | None = None) -> LicenseModel:
    m = m or LicenseModel(id=e.id)
    m.key = e.key
    m.customer_id = e.customer_id
    m.rank = e.rank
    m.status = e.status
    m.issued_at = to_db_datetime(e.issued_at)
    m.valid_until = e.valid_until
    m.revoke_reason = e.revoke_reason
    return m
