"""Перевод доменных ошибок в HTTP-ответы.

Один обработчик на все ошибки домена:
    NotFoundError     → 404
    BusinessRuleError → 409
Тело — формат из api.md: {"detail": {"code": ..., "message": ...}}.
422 FastAPI формирует сам, его не трогаем.
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.domain.errors import DomainError, NotFoundError


def domain_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, DomainError)
    status_code = 404 if isinstance(exc, NotFoundError) else 409
    return JSONResponse(
        status_code=status_code,
        content={"detail": {"code": exc.code, "message": exc.message}},
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, domain_error_handler)
