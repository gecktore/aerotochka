"""Сценарии работы с лицензиями: выдать, найти, приостановить, возобновить,
отозвать, продлить."""

# Метод `list` ниже перекрыл бы встроенный list в аннотациях -> list[License].
from __future__ import annotations

from datetime import date, datetime, time, timedelta
from uuid import UUID

from app.application.dto import LicenseFilters, LicenseView, Page
from app.application.ports.clock import Clock
from app.application.ports.unit_of_work import UnitOfWork
from app.domain.entities.license import REPLACED_REASON, License
from app.domain.enums import FlightRank
from app.domain.errors import (
    ActiveLicenseExists,
    CustomerNotFound,
    DailyLimitReached,
    LicenseNotFound,
)
from app.domain.services.license_key import generate_license_key


class LicenseUseCases:
    def __init__(self, uow: UnitOfWork, clock: Clock, daily_limit: int) -> None:
        self.uow = uow
        self.clock = clock
        self.daily_limit = daily_limit

    def issue(self, customer_id: UUID, rank: FlightRank) -> LicenseView:
        """Выдать лицензию.

        Порядок проверок:
          0. взять блокировку выдачи (до подсчёта!)
          1. покупатель есть                         → CUSTOMER_NOT_FOUND
          2. сегодня (по Москве) выдано < лимита     → DAILY_LIMIT_REACHED
          3. покупателю 18+ на сегодня               → CUSTOMER_UNDERAGE
          4. нет действующей того же/выше ранга      → ACTIVE_LICENSE_EXISTS
          5. есть действующая ниже ранга → это повышение: старую отзываем
        Подсчёт и запись — в одной транзакции под одной блокировкой, поэтому
        параллельные запросы не могут оба увидеть «выдано 2».
        """
        with self.uow:
            self.uow.issuance_lock.acquire()

            customer = self.uow.customers.get(customer_id)
            if customer is None:
                raise CustomerNotFound()

            now = self.clock.now()
            today = now.date()

            issued_today = self._count_issued_on(today, now)
            if issued_today >= self.daily_limit:
                raise DailyLimitReached(
                    f"За {today.isoformat()} уже выдано {issued_today} лицензии, лимит — {self.daily_limit}"
                )

            customer.ensure_adult_on(today)

            active = self._active_licenses(customer.id, today)
            for lic in active:
                if lic.rank.covers(rank):
                    raise ActiveLicenseExists(
                        f"У покупателя уже есть действующая лицензия ранга {lic.rank}"
                    )

            # Повышение: все действующие лицензии ниже рангом заменяются новой.
            for lic in active:
                lic.revoke(REPLACED_REASON, today)
                self.uow.licenses.save(lic)

            new_license = License.issue(customer.id, rank, generate_license_key(), now)
            self.uow.licenses.add(new_license)
            self.uow.commit()
            return LicenseView.from_entity(new_license, today)

    def renew(self, license_id: UUID) -> LicenseView:
        """Продлить лицензию (контракт и обоснование — docs/license.md).

          1. лицензия есть                                  → LICENSE_NOT_FOUND
          2. в базе active (не suspended / revoked)         → INVALID_LICENSE_TRANSITION
          3. попадает в окно продления                      → RENEWAL_TOO_EARLY / RENEWAL_PERIOD_EXPIRED
          4. у покупателя нет ДРУГОЙ действующей лицензии   → ACTIVE_LICENSE_EXISTS
        Продление — не выдача: дневной лимит не расходует.
        """
        with self.uow:
            lic = self._get_license(license_id)
            today = self.clock.today()

            # Сначала правила самой лицензии (2–3), потом — связь с остальными (4).
            others_active = [
                other for other in self._active_licenses(lic.customer_id, today)
                if other.id != lic.id
            ]
            lic.renew(today)
            if others_active:
                raise ActiveLicenseExists(
                    f"У покупателя уже есть другая действующая лицензия "
                    f"ранга {others_active[0].rank} — продлевать старую нельзя"
                )
            return self._save(lic, today)

    def get(self, license_id: UUID) -> LicenseView:
        with self.uow:
            return LicenseView.from_entity(self._get_license(license_id), self.clock.today())

    def list(self, filters: LicenseFilters, limit: int, offset: int) -> Page[LicenseView]:
        with self.uow:
            today = self.clock.today()
            items, total = self.uow.licenses.list(filters, today, limit, offset)
            return Page([LicenseView.from_entity(lic, today) for lic in items], total, limit, offset)

    def suspend(self, license_id: UUID) -> LicenseView:
        with self.uow:
            lic = self._get_license(license_id)
            today = self.clock.today()
            lic.suspend(today)
            return self._save(lic, today)

    def resume(self, license_id: UUID) -> LicenseView:
        with self.uow:
            lic = self._get_license(license_id)
            today = self.clock.today()
            lic.resume(today)
            return self._save(lic, today)

    def revoke(self, license_id: UUID, reason: str) -> LicenseView:
        with self.uow:
            lic = self._get_license(license_id)
            today = self.clock.today()
            lic.revoke(reason, today)
            return self._save(lic, today)

    # ---------- вспомогательное ----------

    def _count_issued_on(self, day: date, now: datetime) -> int:
        """Сколько лицензий выдано за календарный день по Москве."""
        day_start = datetime.combine(day, time.min, tzinfo=now.tzinfo)
        return self.uow.licenses.count_issued_between(day_start, day_start + timedelta(days=1))

    def _active_licenses(self, customer_id: UUID, today: date) -> list[License]:
        return [lic for lic in self.uow.licenses.list_by_customer(customer_id) if lic.is_active(today)]

    def _save(self, lic: License, today: date) -> LicenseView:
        self.uow.licenses.save(lic)
        self.uow.commit()
        return LicenseView.from_entity(lic, today)

    def _get_license(self, license_id: UUID) -> License:
        lic = self.uow.licenses.get(license_id)
        if lic is None:
            raise LicenseNotFound()
        return lic
