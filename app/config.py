"""Настройки приложения.

Берутся из переменных окружения, у всех есть значения по умолчанию:
    AEROTOCHKA_DATABASE_URL       — строка подключения SQLAlchemy
    AEROTOCHKA_DAILY_LICENSE_LIMIT — сколько лицензий можно выдать за день
"""

import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Settings:
    database_url: str = "sqlite:///./aerotochka.db"
    daily_license_limit: int = 3


@lru_cache
def get_settings() -> Settings:
    """Читаем окружение один раз и дальше отдаём тот же объект."""
    defaults = Settings()
    return Settings(
        database_url=os.getenv("AEROTOCHKA_DATABASE_URL", defaults.database_url),
        daily_license_limit=int(
            os.getenv("AEROTOCHKA_DAILY_LICENSE_LIMIT", defaults.daily_license_limit)
        ),
    )
