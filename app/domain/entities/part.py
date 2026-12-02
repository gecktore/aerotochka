"""Сущность «Запчасть»: привязка к дрону и смена типа.

created_at нет в ER-схеме и в ответах API: это наше служебное поле, чтобы
список /parts, как и остальные списки, сортировался «новые сверху».
"""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID, uuid4

from app.domain.entities.drone import Drone
from app.domain.enums import DronePurpose
from app.domain.errors import PartAlreadyAttached, PartPurposeMismatch


@dataclass
class Part:
    id: UUID
    name: str
    purpose: DronePurpose
    price: int
    created_at: datetime  # служебное, наружу не отдаётся
    drone_id: UUID | None = None

    # ---------- создание ----------

    @classmethod
    def create(
        cls,
        name: str,
        purpose: DronePurpose,
        price: int,
        now: datetime,
        drone: Drone | None = None,
    ) -> "Part":
        """Новая запчасть; можно сразу привязать к дрону."""
        part = cls(id=uuid4(), name=name, purpose=purpose, price=price, created_at=now)
        if drone is not None:
            part.attach_to(drone)
        return part

    @property
    def is_attached(self) -> bool:
        return self.drone_id is not None

    def fits(self, drone: Drone) -> bool:
        """Подходит ли запчасть дрону: типы должны совпадать."""
        return self.purpose == drone.purpose

    # ---------- привязка ----------

    def attach_to(self, drone: Drone) -> None:
        """Привязать к дрону.

        Перенести с одного дрона на другой одним действием нельзя:
        сначала detach(), потом attach_to().
        """
        if self.drone_id is not None and self.drone_id != drone.id:
            raise PartAlreadyAttached()
        if not self.fits(drone):
            raise PartPurposeMismatch(
                f"Запчасть типа {self.purpose} не подходит дрону типа {drone.purpose}"
            )
        self.drone_id = drone.id

    def detach(self) -> None:
        self.drone_id = None

    # ---------- изменение ----------

    def change_purpose(self, new_purpose: DronePurpose, drone: Drone | None) -> None:
        """Сменить тип.

        drone — дрон, к которому запчасть привязана (None, если свободна).
        У привязанной запчасти новый тип тоже должен совпадать с типом дрона.
        """
        if drone is not None and new_purpose != drone.purpose:
            raise PartPurposeMismatch(
                f"Дрон типа {drone.purpose}, а новый тип запчасти — {new_purpose}"
            )
        self.purpose = new_purpose

    def rename(self, name: str) -> None:
        self.name = name

    def change_price(self, price: int) -> None:
        self.price = price
