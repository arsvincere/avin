# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.symbol import Symbol
from avin.domain.instrument.ticker import Ticker


class InstrumentId(msgspec.Struct, frozen=True):
    provider: Provider
    symbol: Symbol

    def __str__(self) -> str:
        p = self.provider.key().upper()

        return f"{p}:{self.symbol}"

    @property
    def exchange(self) -> Exchange:
        return self.symbol.exchange

    @property
    def category(self) -> Category:
        return self.symbol.category

    @property
    def ticker(self) -> Ticker:
        return self.symbol.ticker

    @classmethod
    def parse(cls, value: str) -> InstrumentId:
        parts = value.strip().split(":", maxsplit=1)
        if len(parts) != 2:
            raise ValueError(
                f"Invalid InstrumentId '{value}'. "
                "Expected format: '<PROVIDER>:<EXCHANGE>.<CATEGORY>.<TICKER>'"
            )

        provider = Provider.from_key(parts[0])
        symbol = Symbol.parse(parts[1])

        return cls(provider, symbol)
