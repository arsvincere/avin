# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence
from typing import override

import msgspec

from avin.domain.chart.bar import Bar
from avin.domain.chrono.time_range import TimeRange
from avin.domain.market.price import Price
from avin.domain.market.price_range import PriceRange
from avin.feature.waves.extremum import Extr
from avin.feature.waves.rank import Rank
from avin.feature.waves.trend_kind import TrendKind


class Trend(msgspec.Struct, frozen=True):
    begin: Extr
    end: Extr
    length: int
    vol: float
    val: float
    kind: TrendKind

    @classmethod
    def from_bars(cls, e1: Extr, e2: Extr, bars: Sequence[Bar]) -> Trend:
        vol = sum(b.volume for b in bars)
        val = sum(b.volume * b.close for b in bars)
        kind = TrendKind.BULL if e1.price < e2.price else TrendKind.BEAR
        return cls(
            begin=e1,
            end=e2,
            length=len(bars),
            vol=vol,
            val=val,
            kind=kind,
        )

    @override
    def __str__(self) -> str:
        sign = "+" if self.is_bull else "-"
        return (
            f"Trend {sign}{self.amp_p}% / {self.length} = {self.speed_p} "
            f"[vol: {self.vol} {self.begin.t} -> {self.end.t}]"
        )

    @property
    def rank(self) -> Rank:
        return Rank(min(self.begin.rank, self.end.rank))

    @property
    def is_bear(self) -> bool:
        return self.kind is TrendKind.BEAR

    @property
    def is_bull(self) -> bool:
        return self.kind is TrendKind.BULL

    @property
    def price_range(self) -> PriceRange:
        low = min(self.begin.price, self.end.price)
        high = max(self.begin.price, self.end.price)
        return PriceRange(Price.from_float(low), Price.from_float(high))

    @property
    def time_range(self) -> TimeRange:
        return TimeRange(self.begin.t, self.end.t)

    @property
    def amp(self) -> float:
        return abs(self.end.price - self.begin.price)

    @property
    def amp_n(self) -> float:
        if self.begin.price == 0.0:
            return 0.0

        return self.amp / self.begin.price

    @property
    def amp_p(self) -> float:
        return round(self.amp_n * 100.0, 2)

    @property
    def speed(self) -> float:
        return self.amp / self.length

    @property
    def speed_n(self) -> float:
        return self.amp_n / self.length

    @property
    def speed_p(self) -> float:
        return round(self.amp_p / self.length, 2)
