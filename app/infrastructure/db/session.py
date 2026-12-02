"""Подключение к базе: engine и фабрика сессий."""

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker


def _lower(value: str | None) -> str | None:
    return value.lower() if value is not None else None


def create_db_engine(database_url: str) -> Engine:
    is_sqlite = database_url.startswith("sqlite")
    engine = create_engine(
        database_url,
        # FastAPI обрабатывает запросы в разных потоках — разрешаем это SQLite.
        # timeout — сколько секунд ждать, пока другая транзакция отпустит базу.
        connect_args={"check_same_thread": False, "timeout": 15} if is_sqlite else {},
    )
    if is_sqlite:
        _configure_sqlite(engine)
    return engine


def _configure_sqlite(engine: Engine) -> None:
    @event.listens_for(engine, "connect")
    def _on_connect(dbapi_connection, _connection_record) -> None:
        # Отключаем «умный» BEGIN драйвера sqlite3 — транзакции начинаем сами (ниже).
        dbapi_connection.isolation_level = None
        # В SQLite внешние ключи по умолчанию ВЫКЛЮЧЕНЫ.
        dbapi_connection.execute("PRAGMA foreign_keys = ON")
        # Встроенный lower() в SQLite понимает только латиницу; заменяем на
        # питоновский, чтобы поиск без учёта регистра работал и с кириллицей.
        dbapi_connection.create_function("lower", 1, _lower, deterministic=True)

    @event.listens_for(engine, "begin")
    def _on_begin(connection) -> None:
        # BEGIN IMMEDIATE сразу берёт блокировку записи. Транзакции идут по
        # очереди, а не падают с «database is locked» при одновременной записи.
        # На этом же держится дневной лимит лицензий (infrastructure/limiter.py).
        connection.exec_driver_sql("BEGIN IMMEDIATE")


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)
