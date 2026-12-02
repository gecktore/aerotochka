"""Репозиторий запчастей на SQLAlchemy."""

# Аннотации вычисляются лениво: иначе метод `list` в классе перекрыл бы
# встроенный list, и `-> list[...]` в следующих методах сломался бы.
from __future__ import annotations

from uuid import UUID

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from app.application.dto import PartFilters
from app.domain.entities.part import Part
from app.infrastructure.db.mappers import part_to_entity, part_to_model
from app.infrastructure.db.models import PartModel


class SqlAlchemyPartRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, part_id: UUID) -> Part | None:
        model = self.session.get(PartModel, part_id)
        return part_to_entity(model) if model else None

    def add(self, part: Part) -> None:
        self.session.add(part_to_model(part))

    def save(self, part: Part) -> None:
        model = self.session.get(PartModel, part.id)
        if model is None:
            self.add(part)
        else:
            part_to_model(part, model)

    def delete(self, part_id: UUID) -> None:
        model = self.session.get(PartModel, part_id)
        if model is not None:
            self.session.delete(model)

    def list(self, filters: PartFilters, limit: int, offset: int) -> tuple[list[Part], int]:
        conditions = self._conditions(filters)
        total = self.session.scalar(
            select(func.count()).select_from(PartModel).where(*conditions)
        ) or 0
        models = self.session.scalars(
            select(PartModel)
            .where(*conditions)
            .order_by(PartModel.created_at.desc(), PartModel.id)
            .limit(limit)
            .offset(offset)
        ).all()
        return [part_to_entity(m) for m in models], total

    def list_by_drone(self, drone_id: UUID) -> list[Part]:
        models = self.session.scalars(select(PartModel).where(PartModel.drone_id == drone_id)).all()
        return [part_to_entity(m) for m in models]

    @staticmethod
    def _conditions(f: PartFilters) -> list[ColumnElement[bool]]:
        c: list[ColumnElement[bool]] = []
        if f.purpose is not None:
            c.append(PartModel.purpose == f.purpose)
        if f.attached is True:
            c.append(PartModel.drone_id.is_not(None))
        elif f.attached is False:
            c.append(PartModel.drone_id.is_(None))
        if f.drone_id is not None:
            c.append(PartModel.drone_id == f.drone_id)
        return c
