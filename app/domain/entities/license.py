"""Сущность «Лицензия пилота» и её правила.

Здесь только то, что можно проверить, глядя на одну лицензию:
срок действия и переходы между статусами. Правила, которым нужны другие
данные (возраст покупателя, лимит в день, другие лицензии), — в use case.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from uuid import UUID, uuid4

from app.domain.enums import FlightRank, LicenseStatus
from app.domain.errors import (
    InvalidLicenseTransition,
    RenewalPeriodExpired,
    RenewalTooEarly,
)

REPLACED_REASON = "заменена новой лицензией"

# Продление (обоснование — в docs/license.md):
RENEWAL_WINDOW_DAYS = 30  # продлить можно за 30 дней до конца срока…
RENEWAL_GRACE_DAYS = 30   # …и в течение 30 дней после истечения


@dataclass
class License:
    id: UUID
    key: str
    customer_id: UUID
    rank: FlightRank
    status: LicenseStatus  # статус, который хранится в базе
    issued_at: datetime
    valid_until: date  # последний день действия (включительно)
    revoke_reason: str | None = None

    # ---------- создание ----------

    @classmethod
    def issue(
        cls,
        customer_id: UUID,
        rank: FlightRank,
        key: str,
        issued_at: datetime,
    ) -> "License":
        """Новая лицензия: статус active, срок — год с даты выдачи.

        issued_at должен быть уже в московском времени: от его даты
        считается valid_until.
        """
        return cls(
            id=uuid4(),
            key=key,
            customer_id=customer_id,
            rank=rank,
            status=LicenseStatus.ACTIVE,
            issued_at=issued_at,
            valid_until=_add_one_year(issued_at.date()),
        )

    # ---------- статус с учётом срока ----------

    def is_past_due(self, today: date) -> bool:
        """Срок прошёл: со дня после valid_until лицензия не действует."""
        return today > self.valid_until

    def effective_status(self, today: date) -> LicenseStatus:
        """Актуальный статус — именно его отдаём в API.

        В базе может лежать active, хотя срок уже прошёл:
        такая лицензия считается expired. Отозванная остаётся revoked.
        """
        if self.status in (LicenseStatus.ACTIVE, LicenseStatus.SUSPENDED) and self.is_past_due(today):
            return LicenseStatus.EXPIRED
        return self.status

    def is_active(self, today: date) -> bool:
        """Действующая: active и не истекла."""
        return self.effective_status(today) == LicenseStatus.ACTIVE

    # ---------- переходы ----------

    def suspend(self, today: date) -> None:
        self._require(today, {LicenseStatus.ACTIVE}, "приостановить")
        self.status = LicenseStatus.SUSPENDED

    def resume(self, today: date) -> None:
        # Истёкшая лицензия даст EXPIRED и не пройдёт проверку.
        self._require(today, {LicenseStatus.SUSPENDED}, "возобновить")
        self.status = LicenseStatus.ACTIVE

    def revoke(self, reason: str, today: date) -> None:
        self._require(today, {LicenseStatus.ACTIVE, LicenseStatus.SUSPENDED}, "отозвать")
        self.status = LicenseStatus.REVOKED
        self.revoke_reason = reason

    def renew(self, today: date) -> None:
        """Продлить ЭТУ ЖЕ лицензию на год (ключ, ранг и id не меняются).

        Можно продлить только лицензию, которая в базе active:
          - ещё действует → не раньше чем за RENEWAL_WINDOW_DAYS до конца срока,
            новый срок = старый valid_until + 1 год (оплаченные дни не теряются);
          - уже истекла  → не позже чем через RENEWAL_GRACE_DAYS после истечения,
            новый срок = сегодня + 1 год (пропущенные дни не «досчитываются»).
        Приостановленную и отозванную продлить нельзя — даже если срок прошёл.

        Правило «одна действующая лицензия у покупателя» требует знать
        другие лицензии, поэтому его проверяет use case.
        """
        if self.status != LicenseStatus.ACTIVE:
            raise InvalidLicenseTransition(
                f"Нельзя продлить лицензию в статусе {self.effective_status(today)}"
            )

        if self.is_active(today):
            opens_on = self.valid_until - timedelta(days=RENEWAL_WINDOW_DAYS)
            if today < opens_on:
                raise RenewalTooEarly(
                    f"Лицензия действует до {self.valid_until.isoformat()}, "
                    f"продлить её можно с {opens_on.isoformat()}"
                )
            self.valid_until = _add_one_year(self.valid_until)
        else:
            closed_after = self.valid_until + timedelta(days=RENEWAL_GRACE_DAYS)
            if today > closed_after:
                raise RenewalPeriodExpired(
                    f"Лицензия истекла {self.valid_until.isoformat()}, продлить её можно было "
                    f"до {closed_after.isoformat()}. Выдайте новую лицензию"
                )
            self.valid_until = _add_one_year(today)

    def _require(self, today: date, allowed: set[LicenseStatus], action: str) -> None:
        current = self.effective_status(today)
        if current not in allowed:
            raise InvalidLicenseTransition(
                f"Нельзя {action} лицензию в статусе {current}"
            )


def _add_one_year(d: date) -> date:
    """d + 1 год. 29 февраля → 28 февраля следующего года."""
    try:
        return d.replace(year=d.year + 1)
    except ValueError:
        return d.replace(year=d.year + 1, day=28)
