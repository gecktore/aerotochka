"""Схемы запросов и ответов для запчастей."""

from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import Field

from app.domain.enums import DronePurpose
from app.presentation.api.schemas.common import InputModel, OutputModel, PatchModel

PartName = Annotated[str, Field(strict=True, min_length=1, max_length=200)]
PositiveInt = Annotated[int, Field(strict=True, gt=0)]


class PartCreateIn(InputModel):
    name: PartName
    purpose: DronePurpose
    price: PositiveInt
    drone_id: UUID | None = None


class PartUpdateIn(PatchModel):
    # {"drone_id": null} — законный запрос «отвязать от дрона».
    nullable_fields: ClassVar[frozenset[str]] = frozenset({"drone_id"})

    name: PartName | None = None
    purpose: DronePurpose | None = None
    price: PositiveInt | None = None
    drone_id: UUID | None = None


class PartOut(OutputModel):
    id: UUID
    name: str
    purpose: DronePurpose
    price: int
    drone_id: UUID | None
