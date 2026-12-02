"""Реализация порта Clock: настоящее московское время.

Москва с 2014 года живёт по UTC+3 без перехода на летнее время, поэтому
хватает фиксированного смещения — не нужна база часовых поясов (tzdata),
которой на Windows по умолчанию нет.
"""

from datetime import date, datetime, timedelta, timezone

MOSCOW_TZ = timezone(timedelta(hours=3), "MSK")


class MoscowClock:
    def now(self) -> datetime:
        return datetime.now(MOSCOW_TZ)

    def today(self) -> date:
        return self.now().date()
