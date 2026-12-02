"""Сценарии работы с дронами: добавить, найти, изменить, купить.

Каждый метод — одна транзакция: `with self.uow:` ... `self.uow.commit()`.
Решения «можно/нельзя» принимают сущности; use case достаёт их из
репозиториев, вызывает методы и сохраняет результат.
"""

from dataclasses import asdict
from typing import Any
from uuid import UUID

from app.application.dto import DroneCreate, DroneFilters, DroneView, Page, PartFilters, PartView
from app.application.ports.clock import Clock
from app.application.ports.unit_of_work import UnitOfWork
from app.domain.entities.drone import Drone
from app.domain.errors import CustomerNotFound, DroneNotFound, DroneSold, SkuAlreadyExists


class DroneUseCases:
    def __init__(self, uow: UnitOfWork, clock: Clock) -> None:
        self.uow = uow
        self.clock = clock

    def create(self, data: DroneCreate) -> DroneView:
        with self.uow:
            self._ensure_sku_free(data.sku)
            drone = Drone.create(**asdict(data), now=self.clock.now())
            self.uow.drones.add(drone)
            self.uow.commit()
            return DroneView.from_entity(drone)

    def get(self, drone_id: UUID) -> DroneView:
        with self.uow:
            return DroneView.from_entity(self._get_drone(drone_id))

    def list(self, filters: DroneFilters, limit: int, offset: int) -> Page[DroneView]:
        with self.uow:
            items, total = self.uow.drones.list(filters, limit, offset)
            return Page([DroneView.from_entity(d) for d in items], total, limit, offset)

    def update(self, drone_id: UUID, changes: dict[str, Any]) -> DroneView:
        with self.uow:
            drone = self._get_drone(drone_id)
            # Проданный дрон не меняется совсем — проверяем раньше уникальности sku.
            if drone.is_sold:
                raise DroneSold()
            if "sku" in changes and changes["sku"] != drone.sku:
                self._ensure_sku_free(changes["sku"])

            purpose_changed = drone.update(changes, now=self.clock.now())

            # Сменился тип дрона — отвязываем запчасти, которые больше не подходят.
            if purpose_changed:
                for part in self.uow.parts.list_by_drone(drone.id):
                    if not part.fits(drone):
                        part.detach()
                        self.uow.parts.save(part)

            self.uow.drones.save(drone)
            self.uow.commit()
            return DroneView.from_entity(drone)

    def list_parts(self, drone_id: UUID, limit: int, offset: int) -> Page[PartView]:
        with self.uow:
            self._get_drone(drone_id)  # 404, если дрона нет
            items, total = self.uow.parts.list(PartFilters(drone_id=drone_id), limit, offset)
            return Page([PartView.from_entity(p) for p in items], total, limit, offset)

    def purchase(self, drone_id: UUID, customer_id: UUID) -> DroneView:
        """Покупка. Порядок: дрон есть → покупатель есть → проверки в Drone.sell()."""
        with self.uow:
            drone = self._get_drone(drone_id)
            customer = self.uow.customers.get(customer_id)
            if customer is None:
                raise CustomerNotFound()

            last_license = self.uow.licenses.last_for_customer(customer.id)
            drone.sell(customer.id, last_license, now=self.clock.now())

            self.uow.drones.save(drone)
            self.uow.commit()
            return DroneView.from_entity(drone)

    # ---------- вспомогательное ----------

    def _get_drone(self, drone_id: UUID) -> Drone:
        drone = self.uow.drones.get(drone_id)
        if drone is None:
            raise DroneNotFound()
        return drone

    def _ensure_sku_free(self, sku: str) -> None:
        if self.uow.drones.get_by_sku(sku) is not None:
            raise SkuAlreadyExists(f"Дрон с sku {sku} уже есть")
