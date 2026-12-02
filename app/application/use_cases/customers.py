"""Сценарии работы с покупателями.

rank покупателя не хранится — каждый раз считается из его лицензий
(current_rank), поэтому все ответы собираются через _view().
"""

from typing import Any
from uuid import UUID

from app.application.dto import (
    CustomerCreate,
    CustomerView,
    LicenseFilters,
    LicenseView,
    Page,
)
from app.application.ports.clock import Clock
from app.application.ports.unit_of_work import UnitOfWork
from app.domain.entities.customer import Customer, current_rank
from app.domain.errors import CustomerNotFound, PhoneAlreadyExists


class CustomerUseCases:
    def __init__(self, uow: UnitOfWork, clock: Clock) -> None:
        self.uow = uow
        self.clock = clock

    def create(self, data: CustomerCreate) -> CustomerView:
        with self.uow:
            self._ensure_phone_free(data.phone)
            customer = Customer.create(
                full_name=data.full_name,
                phone=data.phone,
                birth_date=data.birth_date,
                email=data.email,
                now=self.clock.now(),
            )
            self.uow.customers.add(customer)
            self.uow.commit()
            return self._view(customer)

    def get(self, customer_id: UUID) -> CustomerView:
        with self.uow:
            return self._view(self._get_customer(customer_id))

    def list(self, phone: str | None, limit: int, offset: int) -> Page[CustomerView]:
        with self.uow:
            items, total = self.uow.customers.list(phone, limit, offset)
            return Page([self._view(c) for c in items], total, limit, offset)

    def update(self, customer_id: UUID, changes: dict[str, Any]) -> CustomerView:
        with self.uow:
            customer = self._get_customer(customer_id)

            if "phone" in changes and changes["phone"] != customer.phone:
                self._ensure_phone_free(changes["phone"])
                customer.phone = changes["phone"]
            if "full_name" in changes:
                customer.full_name = changes["full_name"]
            if "email" in changes:
                customer.email = changes["email"]
            if "birth_date" in changes:
                licenses = self.uow.licenses.list_by_customer(customer.id)
                customer.change_birth_date(changes["birth_date"], licenses)

            self.uow.customers.save(customer)
            self.uow.commit()
            return self._view(customer)

    def list_licenses(self, customer_id: UUID, limit: int, offset: int) -> Page[LicenseView]:
        with self.uow:
            self._get_customer(customer_id)
            today = self.clock.today()
            items, total = self.uow.licenses.list(
                LicenseFilters(customer_id=customer_id), today, limit, offset
            )
            return Page([LicenseView.from_entity(lic, today) for lic in items], total, limit, offset)

    # ---------- вспомогательное ----------

    def _view(self, customer: Customer) -> CustomerView:
        licenses = self.uow.licenses.list_by_customer(customer.id)
        return CustomerView.from_entity(customer, current_rank(licenses, self.clock.today()))

    def _get_customer(self, customer_id: UUID) -> Customer:
        customer = self.uow.customers.get(customer_id)
        if customer is None:
            raise CustomerNotFound()
        return customer

    def _ensure_phone_free(self, phone: str) -> None:
        if self.uow.customers.get_by_phone(phone) is not None:
            raise PhoneAlreadyExists(f"Покупатель с телефоном {phone} уже есть")
