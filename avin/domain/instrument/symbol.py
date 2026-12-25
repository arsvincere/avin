# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.ticker import Ticker


class Symbol(msgspec.Struct, frozen=True):
    exchange: Exchange
    category: Category
    ticker: Ticker

    def __str__(self) -> str:
        e = self.exchange.key().upper()
        c = self.category.key().upper()
        t = self.ticker

        return f"{e}.{c}.{t}"

    @classmethod
    def parse(cls, value: str) -> Symbol:
        parts = value.strip().split(".", maxsplit=2)
        if len(parts) != 3:
            raise ValueError(
                f"Invalid Symbol '{value}'. "
                "Expected format: '<EXCHANGE>.<CATEGORY>.<TICKER>'"
            )

        e = Exchange.from_key(parts[0])
        c = Category.from_key(parts[1])
        t = Ticker.from_key(parts[2])

        return cls(e, c, t)
