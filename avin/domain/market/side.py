# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import enum


class Side(enum.IntEnum):
    BUY = 1
    SELL = -1

    def __str__(self) -> str:
        return "Buy" if self is Side.BUY else "Sell"

    @property
    def opposite(self) -> Side:
        return Side.SELL if self is Side.BUY else Side.BUY

    def key(self) -> str:
        return self.name.lower()

    @classmethod
    def from_key(cls, key: str) -> Side:
        normalized = key.strip().lower()
        for member in cls:
            if member.key() == normalized:
                return member

        raise ValueError(
            f"Unknown side '{key}'. "
            f"Available: {', '.join(cls._member_names_)}"
        )
