# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from enum import IntEnum
from typing import override


class TrendKind(IntEnum):
    BEAR = -1
    BULL = 1

    @override
    def __str__(self) -> str:
        return "Bull" if self is TrendKind.BULL else "Bear"

    @property
    def symbol(self) -> str:
        return "⬈" if self is TrendKind.BULL else "⬊"
