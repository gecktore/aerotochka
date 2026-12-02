"""Перечисления предметной области.

StrEnum: значение enum — это строка ("PRO", "fpv"), поэтому его без
преобразований можно отдавать в JSON и хранить в базе.
"""

from enum import StrEnum


class FlightRank(StrEnum):
    """Ранг: у дрона — какой нужен для покупки, у лицензии — какой выдан."""

    ROOKIE = "ROOKIE"
    PILOT = "PILOT"
    PRO = "PRO"
    ACE = "ACE"

    @property
    def level(self) -> int:
        """Числовой уровень 1–4, чтобы ранги можно было сравнивать."""
        return _RANK_LEVELS[self]

    def covers(self, required: "FlightRank") -> bool:
        """Лицензия ранга self позволяет купить дрон ранга required?

        Правило ТЗ: лицензия ранга N даёт право на дроны рангов 1..N.
        """
        return self.level >= required.level


_RANK_LEVELS = {
    FlightRank.ROOKIE: 1,
    FlightRank.PILOT: 2,
    FlightRank.PRO: 3,
    FlightRank.ACE: 4,
}


class DronePurpose(StrEnum):
    """Назначение дрона (и тип запчасти — он должен совпадать с дроном)."""

    TOY = "toy"
    CAMERA = "camera"
    FPV = "fpv"
    AGRO = "agro"
    CARGO = "cargo"
    INSPECTION = "inspection"


class DroneStatus(StrEnum):
    IN_STOCK = "in_stock"
    SOLD = "sold"
    WITHDRAWN = "withdrawn"


class LicenseStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    REVOKED = "revoked"
    EXPIRED = "expired"
