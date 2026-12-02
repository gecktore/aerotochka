"""Эндпоинты /customers."""

from uuid import UUID

from fastapi import APIRouter, status

from app.application.dto import CustomerCreate
from app.presentation.api.deps import CustomerUC, Limit, Offset
from app.presentation.api.schemas.common import PageOut, error_responses
from app.presentation.api.schemas.customers import CustomerCreateIn, CustomerOut, CustomerUpdateIn
from app.presentation.api.schemas.licenses import LicenseOut

router = APIRouter(prefix="/customers", tags=["Покупатели"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=CustomerOut,
    responses=error_responses(409),
    summary="Добавить покупателя",
)
def create_customer(body: CustomerCreateIn, uc: CustomerUC):
    return uc.create(CustomerCreate(**body.model_dump()))


@router.get("", response_model=PageOut[CustomerOut], summary="Список покупателей")
def list_customers(
    uc: CustomerUC,
    phone: str | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
):
    return uc.list(phone, limit, offset)


@router.get(
    "/{customer_id}",
    response_model=CustomerOut,
    responses=error_responses(404),
    summary="Один покупатель",
)
def get_customer(customer_id: UUID, uc: CustomerUC):
    return uc.get(customer_id)


@router.patch(
    "/{customer_id}",
    response_model=CustomerOut,
    responses=error_responses(404, 409),
    summary="Изменить покупателя",
)
def update_customer(customer_id: UUID, body: CustomerUpdateIn, uc: CustomerUC):
    return uc.update(customer_id, body.changes())


@router.get(
    "/{customer_id}/licenses",
    response_model=PageOut[LicenseOut],
    responses=error_responses(404),
    summary="Лицензии покупателя",
)
def list_customer_licenses(customer_id: UUID, uc: CustomerUC, limit: Limit = 20, offset: Offset = 0):
    return uc.list_licenses(customer_id, limit, offset)
