"""Репозиторий лицензий на SQLAlchemy."""

# Аннотации вычисляются лениво: иначе метод `list` в классе перекрыл бы
# встроенный list, и `-> list[...]` в следующих методах сломался бы.
from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import ColumnElement, and_, func, or_, select
from sqlalchemy.orm import Session

from app.application.dto import LicenseFilters
from app.domain.entities.license import License
from app.domain.enums import LicenseStatus
from app.infrastructure.db.mappers import license_to_entity, license_to_model, to_db_datetime
from app.infrastructure.db.models import LicenseModel

# Статусы, которые «превращаются» в expired после valid_until.
_CAN_EXPIRE = (LicenseStatus.ACTIVE, LicenseStatus.SUSPENDED)


class SqlAlchemyLicenseRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, license_id: UUID) -> License | None:
        model = self.session.get(LicenseModel, license_id)
        return license_to_entity(model) if model else None

    def add(self, license: License) -> None:
        self.session.add(license_to_model(license))

    def save(self, license: License) -> None:
        model = self.session.get(LicenseModel, license.id)
        if model is None:
            self.add(license)
        else:
            license_to_model(license, model)

    def list(
        self, filters: LicenseFilters, today: date, limit: int, offset: int
    ) -> tuple[list[License], int]:
        conditions = self._conditions(filters, today)
        total = self.session.scalar(
            select(func.count()).select_from(LicenseModel).where(*conditions)
        ) or 0
        models = self.session.scalars(
            select(LicenseModel)
            .where(*conditions)
            .order_by(LicenseModel.issued_at.desc(), LicenseModel.id)
            .limit(limit)
            .offset(offset)
        ).all()
        return [license_to_entity(m) for m in models], total

    def list_by_customer(self, customer_id: UUID) -> list[License]:
        models = self.session.scalars(
            select(LicenseModel)
            .where(LicenseModel.customer_id == customer_id)
            .order_by(LicenseModel.issued_at.desc())
        ).all()
        return [license_to_entity(m) for m in models]

    def last_for_customer(self, customer_id: UUID) -> License | None:
        model = self.session.scalar(
            select(LicenseModel)
            .where(LicenseModel.customer_id == customer_id)
            .order_by(LicenseModel.issued_at.desc())
            .limit(1)
        )
        return license_to_entity(model) if model else None

    def count_issued_between(self, start: datetime, end: datetime) -> int:
        return self.session.scalar(
            select(func.count())
            .select_from(LicenseModel)
            .where(
                LicenseModel.issued_at >= to_db_datetime(start),
                LicenseModel.issued_at < to_db_datetime(end),
            )
        ) or 0

    @staticmethod
    def _conditions(f: LicenseFilters, today: date) -> list[ColumnElement[bool]]:
        c: list[ColumnElement[bool]] = []
        if f.customer_id is not None:
            c.append(LicenseModel.customer_id == f.customer_id)
        if f.key is not None:
            c.append(LicenseModel.key == f.key)
        if f.status is not None:
            c.append(_status_condition(f.status, today))
        return c


def _status_condition(status: LicenseStatus, today: date) -> ColumnElement[bool]:
    """Фильтр по АКТУАЛЬНОМУ статусу — то же правило, что License.effective_status.

    В базе может лежать active, хотя срок прошёл, поэтому:
      active/suspended — такой статус в базе И срок не прошёл;
      expired          — expired в базе ИЛИ (active/suspended И срок прошёл);
      revoked          — revoked в базе.
    """
    not_past_due = LicenseModel.valid_until >= today
    past_due = LicenseModel.valid_until < today

    if status in _CAN_EXPIRE:
        return and_(LicenseModel.status == status, not_past_due)
    if status == LicenseStatus.EXPIRED:
        return or_(
            LicenseModel.status == LicenseStatus.EXPIRED,
            and_(LicenseModel.status.in_(_CAN_EXPIRE), past_due),
        )
    return LicenseModel.status == status
