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
    t: Time
    o: float
    h: float
    l: float  # noqa: E741
    c: float
    v: float

    def __str__(self) -> str:
        return f"Bar {self.t} {self.o} {self.h} {self.l} {self.c} {self.v}"

    def __contains__(self, price: float) -> bool:
        return self.l <= price <= self.h

    @property
    def dt(self) -> DateTime:
        return self.t.dt()

    @property
    def kind(self) -> BarKind:
        if self.is_bull():
            return BarKind.BULL

        if self.is_bear():
            return BarKind.BEAR

        return BarKind.NEUTRAL

    def is_bull(self) -> bool:
        return self.o < self.c

    def is_bear(self) -> bool:
        return self.o > self.c

    def is_neutral(self) -> bool:
        return self.o == self.c

    def range(self) -> PriceRange:
        low = Price.from_float(self.l)
        high = Price.from_float(self.h)
        return PriceRange(low, high)

    def body(self) -> PriceRange:
        low = Price.from_float(min(self.o, self.c))
        high = Price.from_float(max(self.o, self.c))
        return PriceRange(low, high)

    def lower(self) -> PriceRange:
        low = Price.from_float(self.l)
        high = Price.from_float(min(self.o, self.c))
        return PriceRange(low, high)

    def upper(self) -> PriceRange:
        low = Price.from_float(max(self.o, self.c))
        high = Price.from_float(self.h)
        return PriceRange(low, high)

    @classmethod
    def join(cls, b1: Bar, b2: Bar) -> Bar:
        if b1.t > b2.t:
            raise ValueError(
                f"Cannot join bars in reverse order: {b1.t} > {b2.t}"
            )

        return cls(
            t=b1.t,
            o=b1.o,
            h=max(b1.h, b2.h),
            l=min(b1.l, b2.l),
            c=b2.c,
            v=b1.v + b2.v,
        )
