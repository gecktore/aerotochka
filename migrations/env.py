"""Окружение Alembic: откуда брать базу и описание таблиц.

- строка подключения — из app.config (как у самого приложения);
- target_metadata — метаданные наших ORM-моделей: по ним
  `alembic revision --autogenerate` понимает, что изменилось.
"""

from logging.config import fileConfig

from alembic import context

import app.infrastructure.db.models  # noqa: F401 — регистрирует таблицы в Base.metadata
from app.config import get_settings
from app.infrastructure.db.base import Base
from app.infrastructure.db.session import create_db_engine

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
DATABASE_URL = get_settings().database_url


def run_migrations_offline() -> None:
    """`alembic upgrade head --sql` — напечатать SQL, не подключаясь к базе."""
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_db_engine(DATABASE_URL)
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            # SQLite не умеет ALTER COLUMN — batch-режим пересоздаёт таблицу.
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
