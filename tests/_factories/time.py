# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.time.day import Day
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.year import Year


def make_time(value: str | int | Time = "2026-01-01 00:00:00") -> Time:
    if isinstance(value, Time):
        return value

    if isinstance(value, int):
        return Time(value)

    return Time.from_str(value)


def make_day(value: str | Day = "2026-01-01") -> Day:
    if isinstance(value, Day):
        return value

    return Day.from_key(value)


def make_year(value: int | Year = 2026) -> Year:
    if isinstance(value, Year):
        return value

    return Year(value)


def make_range(
    begin: str | Time = "2026-01-01 00:00:00",
    end: str | Time = "2026-01-02 00:00:00",
) -> TimeRange:
    b = begin if isinstance(begin, Time) else Time.from_str(begin)
    e = end if isinstance(end, Time) else Time.from_str(end)

    return TimeRange(b, e)
