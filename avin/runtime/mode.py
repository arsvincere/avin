# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import enum


# NOTE: не выпиливать! нужно для Lab, чтобы движки могли смотреть
# текущий режим работы, и DataEngine будет грузить данные не с порта
# а со Storage
class RunMode(enum.StrEnum):
    LAB = "Lab"
    LIVE = "Live"

    def key(self) -> str:
        return self.name.lower()

    @classmethod
    def from_key(cls, key: str) -> RunMode:
        normalized = key.strip().lower()
        for member in cls:
            if member.key() == normalized:
                return member
        raise ValueError(f"Unknown run mode '{key}'")
