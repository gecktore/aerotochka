"""Реализация порта IssuanceLimiter средствами базы данных (SQLite).

Все транзакции у нас начинаются с BEGIN IMMEDIATE (см. session.py): это
сразу берёт блокировку записи на всю базу. Второй такой же запрос — из этого
или ДРУГОГО процесса — ждёт на BEGIN, пока первый не сделает commit, и только
потом считает выданные лицензии. Поэтому acquire() здесь просто гарантирует,
что транзакция уже начата.

Для другой СУБД нужна своя реализация этого порта; use case при этом
не меняется.
"""

from sqlalchemy.orm import Session


class DatabaseIssuanceLimiter:
    def __init__(self, session: Session) -> None:
        self.session = session

    def acquire(self) -> None:
        # session.connection() начинает транзакцию (BEGIN IMMEDIATE), если её ещё нет.
        connection = self.session.connection()
        dialect = connection.dialect.name
        if dialect != "sqlite":
            raise NotImplementedError(f"Блокировка выдачи не реализована для {dialect}")
