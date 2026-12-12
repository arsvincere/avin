# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import math
from bisect import bisect_left
from collections.abc import Iterator, Sequence

from avin.domain.footprint.tick import Tick
from avin.domain.time.day import Day
from avin.domain.time.time_range import TimeRange


class TickPack:
    def __init__(
        self,
        day: Day,
        ticks: Sequence[Tick],
    ) -> None:
        if not ticks:
            raise ValueError("TickPack cannot be empty")

        day_range = TimeRange.from_day(day)
        items: list[Tick] = []

        for tick in ticks:
            _check_tick(tick)
            if items and tick.time < items[-1].time:
                raise ValueError("Ticks must be sorted by time")

            if tick.time not in day_range:
                raise ValueError(f"Tick {tick} is outside day {day}")

            items.append(tick)

        self._day = day
        self._ticks = items

    def __len__(self) -> int:
        return len(self._ticks)

    def __iter__(self) -> Iterator[Tick]:
        return iter(self._ticks)

    def __str__(self) -> str:
        return f"TickPack({self._day}, len={len(self._ticks)})"

    @property
    def day(self) -> Day:
        return self._day

    @property
    def time_range(self) -> TimeRange:
        return TimeRange.from_day(self._day)

    @property
    def ticks(self) -> list[Tick]:
        return list(self._ticks)

    @classmethod
    def from_ticks(cls, ticks: Sequence[Tick]) -> list[TickPack]:
        if not ticks:
            return []

        full_range = TimeRange(
            Day.from_time(ticks[0].time).begin,
            Day.from_time(ticks[-1].time).end,
        )
        packs: list[TickPack] = []

        for day in full_range.to_days():
            left = bisect_left(ticks, day.begin, key=lambda t: t.time)
            right = bisect_left(ticks, day.end, key=lambda t: t.time)
            day_ticks = ticks[left:right]
            if not day_ticks:
                continue

            packs.append(cls(day, day_ticks))

        return packs


def _check_tick(tick: Tick) -> None:
    for name, value in (
        ("price", tick.price),
        ("qty", tick.qty),
        ("amount", tick.amount),
    ):
        if not math.isfinite(value):
            raise ValueError(f"Tick '{name}' must be finite, got {value!r}")

    if tick.qty < 0:
        raise ValueError(f"Tick qty cannot be negative, got {tick.qty!r}")

    if tick.amount < 0:
        raise ValueError(
            f"Tick amount cannot be negative, got {tick.amount!r}"
        )
