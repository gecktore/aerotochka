"""Сценарии работы с запчастями: добавить, найти, изменить/привязать, удалить."""

from typing import Any
from uuid import UUID

from app.application.dto import Page, PartCreate, PartFilters, PartView
from app.application.ports.clock import Clock
from app.application.ports.unit_of_work import UnitOfWork
from app.domain.entities.drone import Drone
from app.domain.entities.part import Part
from app.domain.errors import DroneNotFound, PartAlreadyAttached, PartNotFound


class PartUseCases:
    def __init__(self, uow: UnitOfWork, clock: Clock) -> None:
        self.uow = uow
        self.clock = clock

    def create(self, data: PartCreate) -> PartView:
        with self.uow:
            drone = self._get_drone(data.drone_id) if data.drone_id else None
            part = Part.create(data.name, data.purpose, data.price, self.clock.now(), drone)
            self.uow.parts.add(part)
            self.uow.commit()
            return PartView.from_entity(part)

    def get(self, part_id: UUID) -> PartView:
        with self.uow:
            return PartView.from_entity(self._get_part(part_id))

    def list(self, filters: PartFilters, limit: int, offset: int) -> Page[PartView]:
        with self.uow:
            items, total = self.uow.parts.list(filters, limit, offset)
            return Page([PartView.from_entity(p) for p in items], total, limit, offset)

    def update(self, part_id: UUID, changes: dict[str, Any]) -> PartView:
        """PATCH: name, price, purpose, drone_id — в любой комбинации.

        1. Определяем, к какому дрону запчасть будет привязана ПОСЛЕ запроса.
        2. Меняем purpose (с проверкой по этому дрону).
        3. Привязываем — attach_to ещё раз проверит совпадение типов.
        """
        with self.uow:
            part = self._get_part(part_id)

            if "drone_id" in changes:
                new_drone_id = changes["drone_id"]
                if new_drone_id is None:
                    part.detach()
                    target = None
                else:
                    target = self._get_drone(new_drone_id)
                    if part.is_attached and part.drone_id != target.id:
                        raise PartAlreadyAttached("Сначала отвяжите запчасть от текущего дрона")
            else:
                target = self._get_drone(part.drone_id) if part.drone_id else None

            if "name" in changes:
                part.rename(changes["name"])
            if "price" in changes:
                part.change_price(changes["price"])
            if "purpose" in changes:
                part.change_purpose(changes["purpose"], target)
            if target is not None:
                part.attach_to(target)

            self.uow.parts.save(part)
            self.uow.commit()
            return PartView.from_entity(part)

    def delete(self, part_id: UUID) -> None:
        with self.uow:
            self._get_part(part_id)
            self.uow.parts.delete(part_id)
            self.uow.commit()

    # ---------- вспомогательное ----------

    def _get_part(self, part_id: UUID) -> Part:
        part = self.uow.parts.get(part_id)
        if part is None:
            raise PartNotFound()
        return part

    def _get_drone(self, drone_id: UUID) -> Drone:
        drone = self.uow.drones.get(drone_id)
        if drone is None:
            raise DroneNotFound()
        return drone
