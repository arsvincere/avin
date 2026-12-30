# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import math
from bisect import bisect_left
from collections.abc import Iterator, Sequence

from avin.domain.chart.bar import Bar
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.chrono.year import Year


class BarPack:
    def __init__(
        self,
        tf: TimeFrame,
        year: Year,
        bars: Sequence[Bar],
    ) -> None:
        if not bars:
            raise ValueError("BarPack cannot be empty")

        year_range = TimeRange.from_year(year)
        items: list[Bar] = []

        for bar in bars:
            _check_ohlcv(bar)
            if items:
                prev_t = items[-1].time
                if bar.time < prev_t:
                    raise ValueError("Bars must be sorted by time")
                if bar.time == prev_t:
                    raise ValueError("Bars contain duplicate times")

            if bar.time not in year_range:
                raise ValueError(
                    f"Bar time {bar.time} is outside year {year}"
                )

            if tf.begin_frame(bar.time) != bar.time:
                raise ValueError(
                    f"Bar time {bar.time} is not aligned to timeframe {tf}"
                )

            items.append(bar)

        self._tf = tf
        self._year = year
        self._bars = items

    def __len__(self) -> int:
        return len(self._bars)

    def __iter__(self) -> Iterator[Bar]:
        return iter(self._bars)

    def __str__(self) -> str:
        return f"BarPack({self._tf}, {self._year}, len={len(self._bars)})"

    @property
    def tf(self) -> TimeFrame:
        return self._tf

    @property
    def year(self) -> Year:
        return self._year

    @property
    def time_range(self) -> TimeRange:
        return TimeRange(
            self._bars[0].time,
            self._tf.end_frame(self._bars[-1].time),
        )

    @property
    def bars(self) -> list[Bar]:
        return list(self._bars)

    @classmethod
    def from_bars(
        cls,
        tf: TimeFrame,
        bars: Sequence[Bar],
    ) -> list[BarPack]:
        if not bars:
            return []

        full_range = TimeRange(bars[0].time, tf.end_frame(bars[-1].time))
        packs: list[BarPack] = []

        for year in full_range.to_years():
            left = bisect_left(bars, year.begin, key=lambda b: b.time)
            right = bisect_left(bars, year.end, key=lambda b: b.time)
            year_bars = bars[left:right]
            if not year_bars:
                continue

            packs.append(cls(tf, year, year_bars))

        return packs


def _check_ohlcv(bar: Bar) -> None:
    for name, value in (
        ("open", bar.open),
        ("high", bar.high),
        ("low", bar.low),
        ("close", bar.close),
        ("volume", bar.volume),
    ):
        if not math.isfinite(value):
            raise ValueError(f"Bar '{name}' must be finite, got {value!r}")

    if not bar.low <= bar.open <= bar.high:
        raise ValueError("Bar open is outside range")

    if not bar.low <= bar.close <= bar.high:
        raise ValueError("Bar close is outside range")

    if bar.volume < 0:
        raise ValueError("Bar volume is negative")
