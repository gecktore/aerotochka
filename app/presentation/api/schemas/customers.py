"""Схемы запросов и ответов для покупателей.

Ошибки ввода (формат телефона, дата рождения в будущем) — это 422,
поэтому они проверяются здесь, а не в домене.
"""

from datetime import date, datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import AfterValidator, EmailStr, Field

from app.domain.enums import FlightRank
from app.infrastructure.clock import MOSCOW_TZ
from app.presentation.api.schemas.common import InputModel, OutputModel, PatchModel

PHONE_PATTERN = r"^\+7\d{10}$"


def _not_in_future(value: date) -> date:
    if value > datetime.now(MOSCOW_TZ).date():
        raise ValueError("Дата рождения не может быть в будущем")
    return value


FullName = Annotated[str, Field(strict=True, min_length=1, max_length=200)]
Phone = Annotated[str, Field(strict=True, pattern=PHONE_PATTERN, examples=["+79161234567"])]
BirthDate = Annotated[date, AfterValidator(_not_in_future)]


class CustomerCreateIn(InputModel):
    full_name: FullName
    phone: Phone
    email: EmailStr | None = None
    birth_date: BirthDate


class CustomerUpdateIn(PatchModel):
    # email необязательный — его можно стереть, прислав null.
    nullable_fields: ClassVar[frozenset[str]] = frozenset({"email"})

    full_name: FullName | None = None
    phone: Phone | None = None
    email: EmailStr | None = None
    birth_date: BirthDate | None = None


class CustomerOut(OutputModel):
    id: UUID
    full_name: str
    phone: str
    email: str | None
    birth_date: date
    rank: FlightRank | None
    created_at: datetime
