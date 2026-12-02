"""Эндпоинты /drones.

Роутер «тонкий»: принять запрос → перевести схему в DTO → вызвать use case →
вернуть результат. Никаких бизнес-правил здесь нет.
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status
from fastapi.exceptions import RequestValidationError

from app.application.dto import DroneCreate, DroneFilters
from app.domain.enums import DronePurpose, DroneStatus, FlightRank
from app.presentation.api.deps import DroneUC, Limit, Offset
from app.presentation.api.schemas.common import PageOut, error_responses
from app.presentation.api.schemas.drones import DroneCreateIn, DroneOut, DroneUpdateIn, PurchaseIn
from app.presentation.api.schemas.parts import PartOut

router = APIRouter(prefix="/drones", tags=["Дроны"])

Price = Annotated[int | None, Query(ge=0, description="Цена в копейках, включительно")]


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=DroneOut,
    responses=error_responses(409),
    summary="Добавить дрон",
)
def create_drone(body: DroneCreateIn, uc: DroneUC):
    return uc.create(DroneCreate(**body.model_dump()))


@router.get("", response_model=PageOut[DroneOut], summary="Список дронов")
def list_drones(
    uc: DroneUC,
    purpose: DronePurpose | None = None,
    rank: FlightRank | None = None,
    max_rank: Annotated[FlightRank | None, Query(description="Ранг не выше указанного")] = None,
    status_: Annotated[DroneStatus | None, Query(alias="status")] = None,
    manufacturer: Annotated[str | None, Query(description="Без учёта регистра")] = None,
    has_camera: bool | None = None,
    min_price: Price = None,
    max_price: Price = None,
    customer_id: UUID | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
):
    if min_price is not None and max_price is not None and min_price > max_price:
        # Тот же формат, что у остальных ошибок 422 от FastAPI.
        raise RequestValidationError([{
            "type": "value_error",
            "loc": ("query", "min_price"),
            "msg": "min_price не может быть больше max_price",
            "input": min_price,
        }])

    filters = DroneFilters(
        purpose=purpose, rank=rank, max_rank=max_rank, status=status_,
        manufacturer=manufacturer, has_camera=has_camera,
        min_price=min_price, max_price=max_price, customer_id=customer_id,
    )
    return uc.list(filters, limit, offset)


@router.get(
    "/{drone_id}",
    response_model=DroneOut,
    responses=error_responses(404),
    summary="Один дрон",
)
def get_drone(drone_id: UUID, uc: DroneUC):
    return uc.get(drone_id)


@router.patch(
    "/{drone_id}",
    response_model=DroneOut,
    responses=error_responses(404, 409),
    summary="Изменить дрон",
)
def update_drone(drone_id: UUID, body: DroneUpdateIn, uc: DroneUC):
    return uc.update(drone_id, body.changes())


@router.get(
    "/{drone_id}/parts",
    response_model=PageOut[PartOut],
    responses=error_responses(404),
    summary="Запчасти дрона",
)
def list_drone_parts(drone_id: UUID, uc: DroneUC, limit: Limit = 20, offset: Offset = 0):
    return uc.list_parts(drone_id, limit, offset)


@router.post(
    "/{drone_id}/purchase",
    response_model=DroneOut,
    responses=error_responses(404, 409),
    summary="Купить дрон",
)
def purchase_drone(drone_id: UUID, body: PurchaseIn, uc: DroneUC):
    return uc.purchase(drone_id, body.customer_id)
