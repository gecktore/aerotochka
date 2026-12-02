"""Подделки для тестов."""

from datetime import date, datetime, timedelta

from app.infrastructure.clock import MOSCOW_TZ

START = datetime(2026, 11, 13, 12, 0, tzinfo=MOSCOW_TZ)


class FixedClock:
    """Часы, которые показывают заданное время. Тест может их «перевести»."""

    def __init__(self, now: datetime = START) -> None:
        self._now = now

    def now(self) -> datetime:
        return self._now

    def today(self) -> date:
        return self._now.date()

    def advance(self, **kwargs) -> None:
        self._now += timedelta(**kwargs)
