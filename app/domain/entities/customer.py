"""Сущность «Покупатель».

Формат телефона и «дата рождения не в будущем» проверяет Pydantic-схема
(это 422, ошибка ввода). Здесь — правила, которые зависят от данных:
возраст на дату выдачи лицензий и вычисляемый ранг.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID, uuid4

from app.domain.entities.license import License
from app.domain.enums import FlightRank
from app.domain.errors import CustomerUnderage

ADULT_AGE = 18


@dataclass
class Customer:
    id: UUID
    full_name: str
    phone: str  # +7XXXXXXXXXX
    birth_date: date
    created_at: datetime
    email: str | None = None

    # ---------- создание ----------

    @classmethod
    def create(
        cls,
        full_name: str,
        phone: str,
        birth_date: date,
        now: datetime,
        email: str | None = None,
    ) -> "Customer":
        return cls(
            id=uuid4(),
            full_name=full_name,
            phone=phone,
            birth_date=birth_date,
            created_at=now,
            email=email,
        )

    # ---------- возраст ----------

    def age_on(self, day: date) -> int:
        """Полных лет на дату day."""
        had_birthday = (day.month, day.day) >= (self.birth_date.month, self.birth_date.day)
        return day.year - self.birth_date.year - (0 if had_birthday else 1)

    def is_adult_on(self, day: date) -> bool:
        return self.age_on(day) >= ADULT_AGE

    def ensure_adult_on(self, day: date) -> None:
        """Перед выдачей лицензии: 18+ на дату выдачи, иначе CUSTOMER_UNDERAGE."""
        if not self.is_adult_on(day):
            raise CustomerUnderage(
                f"На {day.isoformat()} покупателю {self.age_on(day)} лет, нужно не меньше {ADULT_AGE}"
            )

    def change_birth_date(self, new_birth_date: date, licenses: Iterable[License]) -> None:
        """Исправить дату рождения.

        Новая дата должна оставлять покупателю 18+ на дату выдачи
        КАЖДОЙ его лицензии (включая отозванные и истёкшие).
        Проверяем на копии, чтобы при ошибке сущность не изменилась.
        """
        candidate = Customer(
            id=self.id,
            full_name=self.full_name,
            phone=self.phone,
            birth_date=new_birth_date,
            created_at=self.created_at,
            email=self.email,
        )
        for lic in licenses:
            issue_day = lic.issued_at.date()
            if not candidate.is_adult_on(issue_day):
                raise CustomerUnderage(
                    f"С датой рождения {new_birth_date.isoformat()} лицензия от "
                    f"{issue_day.isoformat()} оказалась бы выдана несовершеннолетнему"
                )
        self.birth_date = new_birth_date


def current_rank(licenses: Iterable[License], today: date) -> FlightRank | None:
    """Вычисляемое поле `rank` покупателя.

    Ранг действующей лицензии (active и не истекла), иначе None.
    Действующая по правилам одна, но берём максимальную на всякий случай.
    """
    ranks = [lic.rank for lic in licenses if lic.is_active(today)]
    return max(ranks, key=lambda r: r.level, default=None)
