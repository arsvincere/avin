# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec
from avin.domain.market.price import Price


class PriceRange(msgspec.Struct, frozen=True):
    low: Price
    high: Price

    def __post_init__(self) -> None:
        if self.low > self.high:
            raise ValueError(
                f"PriceRange low > high [{self.low}, {self.high}]"
            )

    def __str__(self) -> str:
        return f"[{self.low}, {self.high}]"

    def __contains__(self, p: Price) -> bool:
        return self.low <= p <= self.high

    def width(self) -> float:
        return self.high.value - self.low.value
