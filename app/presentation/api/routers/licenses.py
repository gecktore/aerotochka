"""Эндпоинты /licenses."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.application.dto import LicenseFilters
from app.domain.enums import LicenseStatus
from app.presentation.api.deps import LicenseUC, Limit, Offset
from app.presentation.api.schemas.common import PageOut, error_responses
from app.presentation.api.schemas.licenses import LicenseIssueIn, LicenseOut, RevokeIn

router = APIRouter(prefix="/licenses", tags=["Лицензии"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=LicenseOut,
    responses=error_responses(404, 409),
    summary="Выдать лицензию",
)
def issue_license(body: LicenseIssueIn, uc: LicenseUC):
    return uc.issue(body.customer_id, body.rank)


@router.get("", response_model=PageOut[LicenseOut], summary="Список лицензий")
def list_licenses(
    uc: LicenseUC,
    customer_id: UUID | None = None,
    status_: Annotated[
        LicenseStatus | None, Query(alias="status", description="С учётом истечения срока")
    ] = None,
    key: str | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
):
    filters = LicenseFilters(customer_id=customer_id, status=status_, key=key)
    return uc.list(filters, limit, offset)


@router.get(
    "/{license_id}",
    response_model=LicenseOut,
    responses=error_responses(404),
    summary="Одна лицензия",
)
def get_license(license_id: UUID, uc: LicenseUC):
    return uc.get(license_id)


@router.post(
    "/{license_id}/suspend",
    response_model=LicenseOut,
    responses=error_responses(404, 409),
    summary="Приостановить",
)
def suspend_license(license_id: UUID, uc: LicenseUC):
    return uc.suspend(license_id)


@router.post(
    "/{license_id}/resume",
    response_model=LicenseOut,
    responses=error_responses(404, 409),
    summary="Возобновить",
)
def resume_license(license_id: UUID, uc: LicenseUC):
    return uc.resume(license_id)


@router.post(
    "/{license_id}/revoke",
    response_model=LicenseOut,
    responses=error_responses(404, 409),
    summary="Отозвать",
)
def revoke_license(license_id: UUID, body: RevokeIn, uc: LicenseUC):
    return uc.revoke(license_id, body.reason)


@router.post(
    "/{license_id}/renew",
    response_model=LicenseOut,
    responses=error_responses(404, 409),
    summary="Продлить на год",
    description=(
        "Продлевает ту же лицензию (ключ и ранг не меняются). Можно за 30 дней до "
        "окончания срока (срок + 1 год) или в течение 30 дней после истечения "
        "(сегодня + 1 год). Дневной лимит выдачи не расходует. Подробно — docs/license.md."
    ),
)
def renew_license(license_id: UUID, uc: LicenseUC):
    return uc.renew(license_id)
