# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from datetime import datetime as DateTime

import msgspec

from avin.domain.chart.bar_kind import BarKind
from avin.domain.chrono.time import Time
from avin.domain.market.price import Price
from avin.domain.market.price_range import PriceRange


class Bar(msgspec.Struct, frozen=True):
    time: Time
    open: float
    high: float
    low: float  # noqa: E741
    close: float
    volume: float

    def __str__(self) -> str:
        return (
            f"Bar {self.time} "
            f"{self.open} {self.high} {self.low} {self.close} {self.volume}"
        )

    def __contains__(self, price: float) -> bool:
        return self.low <= price <= self.high

    @property
    def dt(self) -> DateTime:
        return self.time.dt()

    @property
    def kind(self) -> BarKind:
        if self.is_bull():
            return BarKind.BULL

        if self.is_bear():
            return BarKind.BEAR

        return BarKind.NEUTRAL

    def is_bull(self) -> bool:
        return self.open < self.close

    def is_bear(self) -> bool:
        return self.open > self.close

    def is_neutral(self) -> bool:
        return self.open == self.close

    def range(self) -> PriceRange:
        low = Price.from_float(self.low)
        high = Price.from_float(self.high)
        return PriceRange(low, high)

    def body(self) -> PriceRange:
        low = Price.from_float(min(self.open, self.close))
        high = Price.from_float(max(self.open, self.close))
        return PriceRange(low, high)

    def lower(self) -> PriceRange:
        low = Price.from_float(self.low)
        high = Price.from_float(min(self.open, self.close))
        return PriceRange(low, high)

    def upper(self) -> PriceRange:
        low = Price.from_float(max(self.open, self.close))
        high = Price.from_float(self.high)
        return PriceRange(low, high)

    @classmethod
    def join(cls, b1: Bar, b2: Bar) -> Bar:
        if b1.time > b2.time:
            raise ValueError(
                f"Cannot join bars in reverse order: {b1.time} > {b2.time}"
            )

        return cls(
            time=b1.time,
            open=b1.open,
            high=max(b1.high, b2.high),
            low=min(b1.low, b2.low),
            close=b2.close,
            volume=b1.volume + b2.volume,
        )
