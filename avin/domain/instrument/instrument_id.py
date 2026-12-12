# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.ticker import Ticker


class InstrumentId(msgspec.Struct, frozen=True):
    exchange: Exchange
    category: Category
    ticker: Ticker

    def __str__(self) -> str:
        e = self.exchange.key().upper()
        c = self.category.key().upper()
        t = self.ticker

        return f"{e}.{c}.{t}"

    @classmethod
    def parse(cls, value: str) -> InstrumentId:
        parts = value.strip().split(".", maxsplit=2)
        if len(parts) != 3:
            raise ValueError(
                f"Invalid InstrumentId '{value}'. "
                "Expected format: '<EXCHANGE>.<CATEGORY>.<TICKER>'"
            )

        e = Exchange.from_key(parts[0])
        c = Category.from_key(parts[1])
        t = Ticker.from_key(parts[2])

        return cls(e, c, t)
