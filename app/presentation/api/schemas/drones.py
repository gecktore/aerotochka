"""Схемы запросов и ответов для дронов.

Field(strict=True) у чисел, строк и bool: "100" или true вместо числа → 422,
а не тихое преобразование типа.
"""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.domain.enums import DronePurpose, DroneStatus, FlightRank
from app.presentation.api.schemas.common import InputModel, OutputModel, PatchModel

PositiveInt = Annotated[int, Field(strict=True, gt=0)]
Sku = Annotated[str, Field(strict=True, min_length=1, max_length=100)]
Name = Annotated[str, Field(strict=True, min_length=1, max_length=200)]
Manufacturer = Annotated[str, Field(strict=True, min_length=1, max_length=100)]
StrictBool = Annotated[bool, Field(strict=True)]


class DroneCreateIn(InputModel):
    sku: Sku
    name: Name
    manufacturer: Manufacturer
    purpose: DronePurpose
    rank: FlightRank
    weight_g: PositiveInt
    max_flight_time_min: PositiveInt
    max_range_m: PositiveInt
    has_camera: StrictBool = False
    price: PositiveInt


class DroneUpdateIn(PatchModel):
    sku: Sku | None = None
    name: Name | None = None
    manufacturer: Manufacturer | None = None
    purpose: DronePurpose | None = None
    rank: FlightRank | None = None
    weight_g: PositiveInt | None = None
    max_flight_time_min: PositiveInt | None = None
    max_range_m: PositiveInt | None = None
    has_camera: StrictBool | None = None
    price: PositiveInt | None = None
    status: DroneStatus | None = None


class PurchaseIn(InputModel):
    customer_id: UUID


class DroneOut(OutputModel):
    id: UUID
    sku: str
    name: str
    manufacturer: str
    purpose: DronePurpose
    rank: FlightRank
    weight_g: int
    max_flight_time_min: int
    max_range_m: int
    has_camera: bool
    price: int
    status: DroneStatus
    customer_id: UUID | None
    sold_at: datetime | None
    sold_price: int | None
    sold_license_id: UUID | None
    created_at: datetime
    updated_at: datetime
