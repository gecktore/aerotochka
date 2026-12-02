"""DTO (Data Transfer Objects) — то, чем application обменивается с внешним миром.

- *Create / *Filters — входные данные use case-ов (уже проверенные схемой API);
- *View — результат: данные сущности + вычисляемые поля
  (rank покупателя, актуальный status лицензии);
- Page — страница списка.

Изменения для PATCH передаются словарём `changes: dict[str, Any]` — только
те поля, которые клиент реально прислал.
"""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Generic, TypeVar
from uuid import UUID

from app.domain.entities.customer import Customer
from app.domain.entities.drone import Drone
from app.domain.entities.license import License
from app.domain.entities.part import Part
from app.domain.enums import DronePurpose, DroneStatus, FlightRank, LicenseStatus

T = TypeVar("T")


@dataclass(frozen=True)
class Page(Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int


# ---------- входные данные ----------

@dataclass(frozen=True)
class DroneCreate:
    sku: str
    name: str
    manufacturer: str
    purpose: DronePurpose
    rank: FlightRank
    weight_g: int
    max_flight_time_min: int
    max_range_m: int
    price: int
    has_camera: bool = False


@dataclass(frozen=True)
class DroneFilters:
    purpose: DronePurpose | None = None
    rank: FlightRank | None = None
    max_rank: FlightRank | None = None
    status: DroneStatus | None = None
    manufacturer: str | None = None
    has_camera: bool | None = None
    min_price: int | None = None
    max_price: int | None = None
    customer_id: UUID | None = None


@dataclass(frozen=True)
class PartCreate:
    name: str
    purpose: DronePurpose
    price: int
    drone_id: UUID | None = None


@dataclass(frozen=True)
class PartFilters:
    purpose: DronePurpose | None = None
    attached: bool | None = None
    drone_id: UUID | None = None


@dataclass(frozen=True)
class CustomerCreate:
    full_name: str
    phone: str
    birth_date: date
    email: str | None = None


@dataclass(frozen=True)
class LicenseFilters:
    customer_id: UUID | None = None
    status: LicenseStatus | None = None
    key: str | None = None


# ---------- результаты ----------

@dataclass(frozen=True)
class DroneView:
    id: UUID
    sku: str
    name: str
    manufacturer: str
    purpose: DronePurpose
    rank: FlightRank
    weight_g: int
    max_flight_time_min: int
    max_range_m: int
    has_camera: bool
    price: int
    status: DroneStatus
    customer_id: UUID | None
    sold_at: datetime | None
    sold_price: int | None
    sold_license_id: UUID | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_entity(cls, d: Drone) -> "DroneView":
        return cls(
            id=d.id, sku=d.sku, name=d.name, manufacturer=d.manufacturer,
            purpose=d.purpose, rank=d.rank, weight_g=d.weight_g,
            max_flight_time_min=d.max_flight_time_min, max_range_m=d.max_range_m,
            has_camera=d.has_camera, price=d.price, status=d.status,
            customer_id=d.customer_id, sold_at=d.sold_at, sold_price=d.sold_price,
            sold_license_id=d.sold_license_id,
            created_at=d.created_at, updated_at=d.updated_at,
        )


@dataclass(frozen=True)
class PartView:
    id: UUID
    name: str
    purpose: DronePurpose
    price: int
    drone_id: UUID | None

    @classmethod
    def from_entity(cls, p: Part) -> "PartView":
        return cls(id=p.id, name=p.name, purpose=p.purpose, price=p.price, drone_id=p.drone_id)


@dataclass(frozen=True)
class CustomerView:
    id: UUID
    full_name: str
    phone: str
    email: str | None
    birth_date: date
    rank: FlightRank | None  # вычисляемое: ранг действующей лицензии
    created_at: datetime

    @classmethod
    def from_entity(cls, c: Customer, rank: FlightRank | None) -> "CustomerView":
        return cls(
            id=c.id, full_name=c.full_name, phone=c.phone, email=c.email,
            birth_date=c.birth_date, rank=rank, created_at=c.created_at,
        )


@dataclass(frozen=True)
class LicenseView:
    id: UUID
    key: str
    customer_id: UUID
    rank: FlightRank
    status: LicenseStatus  # актуальный, с учётом истечения
    issued_at: datetime
    valid_until: date
    revoke_reason: str | None

    @classmethod
    def from_entity(cls, lic: License, today: date) -> "LicenseView":
        return cls(
            id=lic.id, key=lic.key, customer_id=lic.customer_id, rank=lic.rank,
            status=lic.effective_status(today),
            issued_at=lic.issued_at, valid_until=lic.valid_until,
            revoke_reason=lic.revoke_reason,
        )
