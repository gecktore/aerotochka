"""Точка входа: собираем FastAPI-приложение.

Запуск:  uvicorn app.main:app --reload
Swagger: http://127.0.0.1:8000/docs
"""

from fastapi import APIRouter, FastAPI

from app.presentation.api.errors import register_error_handlers
from app.presentation.api.routers import customers, drones, licenses, parts

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    app = FastAPI(
        title="АэроТочка",
        description="API магазина дронов: каталог, запчасти, покупатели и лицензии пилотов.",
        version="1.0.0",
    )

    api = APIRouter(prefix=API_PREFIX)
    for module in (drones, parts, customers, licenses):
        api.include_router(module.router)
    app.include_router(api)

    register_error_handlers(app)
    return app


app = create_app()
