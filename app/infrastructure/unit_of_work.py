"""Реализация порта UnitOfWork на сессии SQLAlchemy.

Каждый `with uow:` — новая сессия (= транзакция). Все репозитории внутри
работают через одну и ту же сессию, поэтому commit сохраняет всё разом.
Если commit не вызван (например, бизнес-правило бросило ошибку),
при выходе из with изменения откатываются.
"""

from typing import Self

from sqlalchemy.orm import Session, sessionmaker

from app.infrastructure.limiter import DatabaseIssuanceLimiter
from app.infrastructure.repositories.customers import SqlAlchemyCustomerRepository
from app.infrastructure.repositories.drones import SqlAlchemyDroneRepository
from app.infrastructure.repositories.licenses import SqlAlchemyLicenseRepository
from app.infrastructure.repositories.parts import SqlAlchemyPartRepository


class SqlAlchemyUnitOfWork:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def __enter__(self) -> Self:
        self.session = self._session_factory()
        self.drones = SqlAlchemyDroneRepository(self.session)
        self.parts = SqlAlchemyPartRepository(self.session)
        self.customers = SqlAlchemyCustomerRepository(self.session)
        self.licenses = SqlAlchemyLicenseRepository(self.session)
        self.issuance_lock = DatabaseIssuanceLimiter(self.session)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        # После успешного commit откатывать нечего — rollback ничего не сделает.
        self.rollback()
        self.session.close()

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()
