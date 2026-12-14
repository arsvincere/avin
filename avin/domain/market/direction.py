# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import enum

from avin.domain.market.side import Side


class Direction(enum.IntEnum):
    LONG = 1
    SHORT = -1

    def __str__(self) -> str:
        return "Long" if self is Direction.LONG else "Short"

    @property
    def entry_side(self) -> Side:
        return Side.BUY if self is Direction.LONG else Side.SELL

    @property
    def exit_side(self) -> Side:
        return Side.SELL if self is Direction.LONG else Side.BUY

    @property
    def opposite(self) -> Direction:
        return Direction.SHORT if self is Direction.LONG else Direction.LONG

    def key(self) -> str:
        return self.name.lower()

    @classmethod
    def from_side(cls, side: Side) -> Direction:
        return cls.LONG if side is Side.BUY else cls.SHORT

    @classmethod
    def from_key(cls, key: str) -> Direction:
        normalized = key.strip().lower()
        for member in cls:
            if member.key() == normalized:
                return member

        raise ValueError(
            f"Unknown direction '{key}'. "
            f"Available: {', '.join(cls._member_names_)}"
        )
