"""Порт «Единица работы» (Unit of Work).

Один use case = одна транзакция. UoW открывает транзакцию, даёт доступ
ко всем репозиториям и в конце либо фиксирует всё (commit), либо
откатывает всё, если по дороге случилась ошибка.

    with uow:
        drone = uow.drones.get(drone_id)
        drone.sell(...)
        uow.drones.save(drone)
        uow.commit()       # без commit изменения не сохранятся
"""

from typing import Protocol, Self

from app.application.ports.issuance_limiter import IssuanceLimiter
from app.application.ports.repositories import (
    CustomerRepository,
    DroneRepository,
    LicenseRepository,
    PartRepository,
)


class UnitOfWork(Protocol):
    drones: DroneRepository
    parts: PartRepository
    customers: CustomerRepository
    licenses: LicenseRepository
    issuance_lock: IssuanceLimiter  # блокировка в рамках этой же транзакции

    def __enter__(self) -> Self: ...
    def __exit__(self, exc_type, exc, tb) -> None:
        """Выход из with: откатить незафиксированное и закрыть соединение."""
        ...
    def commit(self) -> None: ...
    def rollback(self) -> None: ...
