"""Общие схемы: базовые классы, пагинация, формат ошибки."""

from typing import Any, ClassVar, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, model_validator

T = TypeVar("T")


class InputModel(BaseModel):
    """Тело запроса. Лишние поля (в том числе id, status и т. п.) → 422."""

    model_config = ConfigDict(extra="forbid")


class PatchModel(InputModel):
    """Тело PATCH: все поля необязательные, меняется только то, что прислали.

    Явный null разрешён только для полей из nullable_fields
    (например, drone_id у запчасти — «отвязать»). {"price": null} → 422.
    """

    nullable_fields: ClassVar[frozenset[str]] = frozenset()

    @model_validator(mode="after")
    def _forbid_null(self):
        for name in self.model_fields_set:
            if getattr(self, name) is None and name not in self.nullable_fields:
                raise ValueError(f"Поле {name} не может быть null")
        return self

    def changes(self) -> dict[str, Any]:
        """Только реально присланные поля — то, что ждут use case-ы."""
        return {name: getattr(self, name) for name in self.model_fields_set}


class OutputModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PageOut(OutputModel, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorOut(BaseModel):
    """Формат ошибок 404 и 409 из api.md."""

    detail: ErrorDetail


def error_responses(*codes: int) -> dict[int | str, dict[str, Any]]:
    """Описание ошибок для Swagger: responses=error_responses(404, 409)."""
    descriptions = {404: "Объект не найден", 409: "Нарушено бизнес-правило"}
    return {code: {"model": ErrorOut, "description": descriptions[code]} for code in codes}
