# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from enum import IntEnum
from typing import override


class Rank(IntEnum):
    R0 = 0
    R1 = 1
    R2 = 2
    R3 = 3
    R4 = 4

    @override
    def __str__(self) -> str:
        return self.name

    def next(self) -> Rank | None:
        if self is Rank.R4:
            return None

        return Rank(self.value + 1)

    def prev(self) -> Rank | None:
        if self is Rank.R0:
            return None

        return Rank(self.value - 1)
