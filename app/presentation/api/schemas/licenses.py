"""Схемы запросов и ответов для лицензий."""

from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from pydantic import StringConstraints

from app.domain.enums import FlightRank, LicenseStatus
from app.presentation.api.schemas.common import InputModel, OutputModel


class LicenseIssueIn(InputModel):
    customer_id: UUID
    rank: FlightRank


class RevokeIn(InputModel):
    # strip_whitespace: строка из одних пробелов тоже считается пустой → 422.
    reason: Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1)]


class LicenseOut(OutputModel):
    id: UUID
    key: str
    customer_id: UUID
    rank: FlightRank
    status: LicenseStatus
    issued_at: datetime
    valid_until: date
    revoke_reason: str | None
