"""ORM-модели SQLAlchemy — описание таблиц по ER-схеме.

Это НЕ доменные сущности: модели знают про таблицы и колонки, сущности —
про бизнес-правила. Между ними переводят мапперы (mappers.py).

Время хранится в UTC без часового пояса (SQLite не умеет хранить пояс),
перевод в московское — тоже в мапперах.
"""

import uuid
from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import (
    CHAR,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.enums import DronePurpose, DroneStatus, FlightRank, LicenseStatus
from app.infrastructure.db.base import Base


def enum_type(enum_cls: type[StrEnum]) -> Enum:
    """Enum, который хранится строкой-значением ("in_stock"), а не именем ("IN_STOCK").

    native_enum=False — в SQLite нет типа ENUM, будет VARCHAR + CHECK.
    """
    return Enum(
        enum_cls,
        name=enum_cls.__name__.lower(),
        native_enum=False,
        create_constraint=True,
        length=20,
        values_callable=lambda e: [m.value for m in e],
    )


class CustomerModel(Base):
    __tablename__ = "customer"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200))
    phone: Mapped[str] = mapped_column(CHAR(12), unique=True)
    email: Mapped[str | None] = mapped_column(String(254))
    birth_date: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime, index=True)


class LicenseModel(Base):
    __tablename__ = "license"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    key: Mapped[str] = mapped_column(CHAR(36), unique=True)
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("customer.id"), index=True)
    rank: Mapped[FlightRank] = mapped_column(enum_type(FlightRank))
    status: Mapped[LicenseStatus] = mapped_column(enum_type(LicenseStatus))
    issued_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    valid_until: Mapped[date] = mapped_column(Date)
    revoke_reason: Mapped[str | None] = mapped_column(Text)


class DroneModel(Base):
    __tablename__ = "drone"
    __table_args__ = (
        CheckConstraint("weight_g > 0", name="weight_positive"),
        CheckConstraint("max_flight_time_min > 0", name="flight_time_positive"),
        CheckConstraint("max_range_m > 0", name="range_positive"),
        CheckConstraint("price > 0", name="price_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    sku: Mapped[str] = mapped_column(String(100), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    manufacturer: Mapped[str] = mapped_column(String(100))
    purpose: Mapped[DronePurpose] = mapped_column(enum_type(DronePurpose))
    rank: Mapped[FlightRank] = mapped_column(enum_type(FlightRank))
    weight_g: Mapped[int] = mapped_column(Integer)
    max_flight_time_min: Mapped[int] = mapped_column(Integer)
    max_range_m: Mapped[int] = mapped_column(Integer)
    has_camera: Mapped[bool] = mapped_column(Boolean, default=False)
    price: Mapped[int] = mapped_column(Integer)
    status: Mapped[DroneStatus] = mapped_column(enum_type(DroneStatus))
    customer_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("customer.id"), index=True)
    sold_at: Mapped[datetime | None] = mapped_column(DateTime)
    sold_price: Mapped[int | None] = mapped_column(Integer)
    sold_license_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("license.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime)


class PartModel(Base):
    __tablename__ = "part"
    __table_args__ = (CheckConstraint("price > 0", name="price_positive"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    purpose: Mapped[DronePurpose] = mapped_column(enum_type(DronePurpose))
    price: Mapped[int] = mapped_column(Integer)
    drone_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("drone.id"), index=True)
    # Нет в ER-схеме: служебное поле для сортировки списка (см. docs/decisions.md).
    created_at: Mapped[datetime] = mapped_column(DateTime, index=True)
