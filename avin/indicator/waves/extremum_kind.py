# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from enum import IntEnum
from typing import override


class ExtremumKind(IntEnum):
    MIN = -1
    MAX = 1

    @override
    def __str__(self) -> str:
        return "Max" if self is ExtremumKind.MAX else "Min"

    @property
    def symbol(self) -> str:
        return "" if self is ExtremumKind.MAX else ""
