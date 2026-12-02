"""Репозиторий дронов на SQLAlchemy."""

# Аннотации вычисляются лениво: иначе метод `list` в классе перекрыл бы
# встроенный list, и `-> list[...]` в следующих методах сломался бы.
from __future__ import annotations

from uuid import UUID

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from app.application.dto import DroneFilters
from app.domain.entities.drone import Drone
from app.domain.enums import FlightRank
from app.infrastructure.db.mappers import drone_to_entity, drone_to_model
from app.infrastructure.db.models import DroneModel


class SqlAlchemyDroneRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, drone_id: UUID) -> Drone | None:
        model = self.session.get(DroneModel, drone_id)
        return drone_to_entity(model) if model else None

    def get_by_sku(self, sku: str) -> Drone | None:
        model = self.session.scalar(select(DroneModel).where(DroneModel.sku == sku))
        return drone_to_entity(model) if model else None

    def add(self, drone: Drone) -> None:
        self.session.add(drone_to_model(drone))

    def save(self, drone: Drone) -> None:
        model = self.session.get(DroneModel, drone.id)
        if model is None:
            self.add(drone)
        else:
            drone_to_model(drone, model)

    def list(self, filters: DroneFilters, limit: int, offset: int) -> tuple[list[Drone], int]:
        conditions = self._conditions(filters)
        total = self.session.scalar(
            select(func.count()).select_from(DroneModel).where(*conditions)
        ) or 0
        models = self.session.scalars(
            select(DroneModel)
            .where(*conditions)
            .order_by(DroneModel.created_at.desc(), DroneModel.id)
            .limit(limit)
            .offset(offset)
        ).all()
        return [drone_to_entity(m) for m in models], total

    @staticmethod
    def _conditions(f: DroneFilters) -> list[ColumnElement[bool]]:
        """Фильтры → список условий WHERE (объединяются через AND)."""
        c: list[ColumnElement[bool]] = []
        if f.purpose is not None:
            c.append(DroneModel.purpose == f.purpose)
        if f.rank is not None:
            c.append(DroneModel.rank == f.rank)
        if f.max_rank is not None:
            allowed = [r for r in FlightRank if f.max_rank.covers(r)]
            c.append(DroneModel.rank.in_(allowed))
        if f.status is not None:
            c.append(DroneModel.status == f.status)
        if f.manufacturer is not None:
            c.append(func.lower(DroneModel.manufacturer) == f.manufacturer.lower())
        if f.has_camera is not None:
            c.append(DroneModel.has_camera == f.has_camera)
        if f.min_price is not None:
            c.append(DroneModel.price >= f.min_price)
        if f.max_price is not None:
            c.append(DroneModel.price <= f.max_price)
        if f.customer_id is not None:
            c.append(DroneModel.customer_id == f.customer_id)
        return c
