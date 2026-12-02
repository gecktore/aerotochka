"""Зависимости FastAPI — здесь собирается приложение («composition root»).

Только в этом файле presentation знает, какие РЕАЛИЗАЦИИ портов используются
(SQLAlchemy, московские часы). Роутеры получают уже
готовые use case-ы. В тестах любую зависимость можно подменить через
app.dependency_overrides — например, часы с фиксированной датой.
"""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends, Query
from sqlalchemy.orm import Session, sessionmaker

from app.application.ports.clock import Clock
from app.application.ports.unit_of_work import UnitOfWork
from app.application.use_cases.customers import CustomerUseCases
from app.application.use_cases.drones import DroneUseCases
from app.application.use_cases.licenses import LicenseUseCases
from app.application.use_cases.parts import PartUseCases
from app.config import get_settings
from app.infrastructure.clock import MoscowClock
from app.infrastructure.db.session import create_db_engine, create_session_factory
from app.infrastructure.unit_of_work import SqlAlchemyUnitOfWork

# ---------- инфраструктура (создаётся один раз) ----------


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    engine = create_db_engine(get_settings().database_url)
    return create_session_factory(engine)


@lru_cache
def get_clock() -> Clock:
    return MoscowClock()


def get_uow(
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> UnitOfWork:
    # Новый UoW на каждый запрос.
    return SqlAlchemyUnitOfWork(session_factory)


# ---------- use case-ы ----------


def get_drone_use_cases(
    uow: Annotated[UnitOfWork, Depends(get_uow)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> DroneUseCases:
    return DroneUseCases(uow, clock)


def get_part_use_cases(
    uow: Annotated[UnitOfWork, Depends(get_uow)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> PartUseCases:
    return PartUseCases(uow, clock)


def get_customer_use_cases(
    uow: Annotated[UnitOfWork, Depends(get_uow)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> CustomerUseCases:
    return CustomerUseCases(uow, clock)


def get_license_use_cases(
    uow: Annotated[UnitOfWork, Depends(get_uow)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> LicenseUseCases:
    return LicenseUseCases(uow, clock, get_settings().daily_license_limit)


DroneUC = Annotated[DroneUseCases, Depends(get_drone_use_cases)]
PartUC = Annotated[PartUseCases, Depends(get_part_use_cases)]
CustomerUC = Annotated[CustomerUseCases, Depends(get_customer_use_cases)]
LicenseUC = Annotated[LicenseUseCases, Depends(get_license_use_cases)]

# ---------- пагинация (общая для всех списков) ----------

Limit = Annotated[int, Query(ge=1, le=100, description="Сколько вернуть, 1–100")]
Offset = Annotated[int, Query(ge=0, description="Сколько пропустить")]
