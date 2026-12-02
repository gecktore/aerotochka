"""Порт «Часы».

Use case-ы не вызывают datetime.now() сами: время им даёт Clock.
В приложении это настоящее московское время, в тестах — любая нужная дата.
"""

from datetime import date, datetime
from typing import Protocol


class Clock(Protocol):
    def now(self) -> datetime:
        """Текущий момент с часовым поясом Москвы (UTC+3)."""
        ...

    def today(self) -> date:
        """Текущая дата по Москве."""
        ...
