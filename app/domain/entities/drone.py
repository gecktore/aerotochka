"""Сущность «Дрон»: изменение, смена статуса и продажа."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from app.domain.entities.license import License
from app.domain.enums import DronePurpose, DroneStatus, FlightRank, LicenseStatus
from app.domain.errors import (
    DroneNotAvailable,
    DroneSold,
    InvalidDroneStatus,
    LicenseExpired,
    LicenseRankTooLow,
    LicenseSuspended,
    NoLicense,
)

# Какие поля можно менять через PATCH /drones/{id} (api.md).
EDITABLE_FIELDS = frozenset({
    "sku", "name", "manufacturer", "purpose", "rank", "weight_g",
    "max_flight_time_min", "max_range_m", "has_camera", "price", "status",
})

# Между какими статусами можно переключать вручную.
MANUAL_STATUSES = frozenset({DroneStatus.IN_STOCK, DroneStatus.WITHDRAWN})


@dataclass
class Drone:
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
    price: int  # копейки
    status: DroneStatus
    created_at: datetime
    updated_at: datetime
    # Заполнены только у проданного дрона:
    customer_id: UUID | None = None
    sold_at: datetime | None = None
    sold_price: int | None = None
    sold_license_id: UUID | None = None

    # ---------- создание ----------

    @classmethod
    def create(
        cls,
        *,
        sku: str,
        name: str,
        manufacturer: str,
        purpose: DronePurpose,
        rank: FlightRank,
        weight_g: int,
        max_flight_time_min: int,
        max_range_m: int,
        price: int,
        now: datetime,
        has_camera: bool = False,
    ) -> "Drone":
        """Новый дрон всегда на складе и без владельца."""
        return cls(
            id=uuid4(),
            sku=sku,
            name=name,
            manufacturer=manufacturer,
            purpose=purpose,
            rank=rank,
            weight_g=weight_g,
            max_flight_time_min=max_flight_time_min,
            max_range_m=max_range_m,
            has_camera=has_camera,
            price=price,
            status=DroneStatus.IN_STOCK,
            created_at=now,
            updated_at=now,
        )

    @property
    def is_sold(self) -> bool:
        return self.status == DroneStatus.SOLD

    # ---------- изменение (PATCH) ----------

    def update(self, changes: dict[str, Any], now: datetime) -> bool:
        """Применить изменения из PATCH.

        Возвращает True, если поменялся purpose: тогда use case должен
        отвязать запчасти, тип которых больше не совпадает.
        """
        unknown = set(changes) - EDITABLE_FIELDS
        if unknown:
            # Сюда попадём только из-за ошибки в коде: схема API таких полей не пропустит.
            raise ValueError(f"Нельзя менять поля: {sorted(unknown)}")

        if self.is_sold:
            raise DroneSold()

        if "status" in changes:
            self._check_manual_status(changes["status"])

        purpose_changed = "purpose" in changes and changes["purpose"] != self.purpose

        for field, value in changes.items():
            setattr(self, field, value)
        self.updated_at = now
        return purpose_changed

    def _check_manual_status(self, new_status: DroneStatus) -> None:
        if new_status not in MANUAL_STATUSES:
            raise InvalidDroneStatus("Перевести дрон в sold можно только покупкой")

    # ---------- продажа ----------

    def sell(self, customer_id: UUID, last_license: License | None, now: datetime) -> None:
        """Продать дрон покупателю.

        last_license — ПОСЛЕДНЯЯ выданная лицензия покупателя (или None).
        now — текущее московское время: от его даты зависит, истекла ли лицензия.

        Порядок проверок (его же рисуем в диаграмме последовательности):
          1. дрон в продаже?             → DRONE_NOT_AVAILABLE
          2. лицензия есть и не отозвана? → NO_LICENSE
          3. не приостановлена?          → LICENSE_SUSPENDED
          4. не истекла?                 → LICENSE_EXPIRED
          5. ранг достаточный?           → LICENSE_RANK_TOO_LOW
        """
        if self.status != DroneStatus.IN_STOCK:
            raise DroneNotAvailable(f"Дрон в статусе {self.status}, купить можно только in_stock")

        self._check_license(last_license, now)
        assert last_license is not None  # проверено выше, подсказка для mypy

        self.status = DroneStatus.SOLD
        self.customer_id = customer_id
        self.sold_at = now
        self.sold_price = self.price  # фиксируем цену на момент покупки
        self.sold_license_id = last_license.id
        self.updated_at = now

    def _check_license(self, lic: License | None, now: datetime) -> None:
        if lic is None:
            raise NoLicense("У покупателя нет лицензий")

        status = lic.effective_status(now.date())
        if status == LicenseStatus.REVOKED:
            raise NoLicense("Последняя лицензия покупателя отозвана")
        if status == LicenseStatus.SUSPENDED:
            raise LicenseSuspended()
        if status == LicenseStatus.EXPIRED:
            raise LicenseExpired(f"Лицензия действовала до {lic.valid_until.isoformat()}")

        if not lic.rank.covers(self.rank):
            raise LicenseRankTooLow(
                f"Для дрона ранга {self.rank} нужна лицензия ранга {self.rank} "
                f"или выше, у покупателя — {lic.rank}"
            )
