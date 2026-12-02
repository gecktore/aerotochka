"""Репозиторий покупателей на SQLAlchemy."""

# Аннотации вычисляются лениво: иначе метод `list` в классе перекрыл бы
# встроенный list, и `-> list[...]` в следующих методах сломался бы.
from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.entities.customer import Customer
from app.infrastructure.db.mappers import customer_to_entity, customer_to_model
from app.infrastructure.db.models import CustomerModel


class SqlAlchemyCustomerRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, customer_id: UUID) -> Customer | None:
        model = self.session.get(CustomerModel, customer_id)
        return customer_to_entity(model) if model else None

    def get_by_phone(self, phone: str) -> Customer | None:
        model = self.session.scalar(select(CustomerModel).where(CustomerModel.phone == phone))
        return customer_to_entity(model) if model else None

    def add(self, customer: Customer) -> None:
        self.session.add(customer_to_model(customer))

    def save(self, customer: Customer) -> None:
        model = self.session.get(CustomerModel, customer.id)
        if model is None:
            self.add(customer)
        else:
            customer_to_model(customer, model)

    def list(self, phone: str | None, limit: int, offset: int) -> tuple[list[Customer], int]:
        conditions = [CustomerModel.phone == phone] if phone is not None else []
        total = self.session.scalar(
            select(func.count()).select_from(CustomerModel).where(*conditions)
        ) or 0
        models = self.session.scalars(
            select(CustomerModel)
            .where(*conditions)
            .order_by(CustomerModel.created_at.desc(), CustomerModel.id)
            .limit(limit)
            .offset(offset)
        ).all()
        return [customer_to_entity(m) for m in models], total
