"""Эндпоинты /parts."""

from uuid import UUID

from fastapi import APIRouter, Response, status

from app.application.dto import PartCreate, PartFilters
from app.domain.enums import DronePurpose
from app.presentation.api.deps import Limit, Offset, PartUC
from app.presentation.api.schemas.common import PageOut, error_responses
from app.presentation.api.schemas.parts import PartCreateIn, PartOut, PartUpdateIn

router = APIRouter(prefix="/parts", tags=["Запчасти"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=PartOut,
    responses=error_responses(404, 409),
    summary="Добавить запчасть",
)
def create_part(body: PartCreateIn, uc: PartUC):
    return uc.create(PartCreate(**body.model_dump()))


@router.get("", response_model=PageOut[PartOut], summary="Список запчастей")
def list_parts(
    uc: PartUC,
    purpose: DronePurpose | None = None,
    attached: bool | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
):
    return uc.list(PartFilters(purpose=purpose, attached=attached), limit, offset)


@router.get(
    "/{part_id}",
    response_model=PartOut,
    responses=error_responses(404),
    summary="Одна запчасть",
)
def get_part(part_id: UUID, uc: PartUC):
    return uc.get(part_id)


@router.patch(
    "/{part_id}",
    response_model=PartOut,
    responses=error_responses(404, 409),
    summary="Изменить, привязать или отвязать",
)
def update_part(part_id: UUID, body: PartUpdateIn, uc: PartUC):
    return uc.update(part_id, body.changes())


@router.delete(
    "/{part_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses=error_responses(404),
    summary="Удалить запчасть",
)
def delete_part(part_id: UUID, uc: PartUC):
    uc.delete(part_id)
