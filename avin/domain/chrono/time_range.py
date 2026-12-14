# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.chrono.day import Day
from avin.domain.chrono.time import Time
from avin.domain.chrono.year import Year


class TimeRange(msgspec.Struct, frozen=True):
    begin: Time
    end: Time

    def __post_init__(self) -> None:
        if self.begin > self.end:
            raise ValueError(
                f"TimeRange begin > end [{self.begin}, {self.end})"
            )

    def __str__(self) -> str:
        return f"[{self.begin}, {self.end})"

    def __contains__(self, value: Time) -> bool:
        return self.begin <= value < self.end

    def __and__(self, other: TimeRange) -> TimeRange | None:
        if not isinstance(other, TimeRange):
            return NotImplemented

        return self.intersect(other)

    def __or__(self, other: TimeRange) -> TimeRange | None:
        if not isinstance(other, TimeRange):
            return NotImplemented

        return self.union(other)

    @property
    def duration(self) -> int:
        return self.end.ts - self.begin.ts

    @property
    def is_empty(self) -> bool:
        return self.begin == self.end

    @property
    def is_single_day(self) -> bool:
        if self.is_empty:
            return True

        begin_day = Day.from_time(self.begin)
        end_day = Day.from_time(Time(self.end.ts - 1))

        return begin_day == end_day

    @property
    def is_single_year(self) -> bool:
        if self.is_empty:
            return True

        begin_year = Year.from_time(self.begin)
        end_year = Year.from_time(Time(self.end.ts - 1))

        return begin_year == end_year

    def intersect(self, other: TimeRange) -> TimeRange | None:
        b = max(self.begin, other.begin)
        e = min(self.end, other.end)
        if b >= e:
            return None

        return TimeRange(b, e)

    def union(self, other: TimeRange) -> TimeRange | None:
        if self.is_empty or other.is_empty:
            return None

        if self.end < other.begin or other.end < self.begin:
            return None

        return TimeRange(
            min(self.begin, other.begin), max(self.end, other.end)
        )

    def split_by_days(self) -> list[TimeRange]:
        result: list[TimeRange] = []
        for d in self.to_days():
            part = self.intersect(TimeRange.from_day(d))
            if part is not None:
                result.append(part)

        return result

    def split_by_years(self) -> list[TimeRange]:
        result: list[TimeRange] = []
        for y in self.to_years():
            part = self.intersect(TimeRange.from_year(y))
            if part is not None:
                result.append(part)

        return result

    def to_days(self) -> list[Day]:
        if self.is_empty:
            return []

        first_day = Day.from_time(self.begin)
        last_day = Day.from_time(Time(self.end.ts - 1))
        days: list[Day] = []
        current = first_day

        while current <= last_day:
            days.append(current)
            current = current.next()

        return days

    def to_years(self) -> list[Year]:
        if self.is_empty:
            return []

        first_year = Year.from_time(self.begin).value
        last_year = Year.from_time(Time(self.end.ts - 1)).value

        return [Year(y) for y in range(first_year, last_year + 1)]

    @classmethod
    def from_day(cls, day: Day) -> TimeRange:
        return cls(day.begin, day.end)

    @classmethod
    def from_days(cls, begin: Day, end: Day) -> TimeRange:
        if begin > end:
            raise ValueError(f"Begin day > end day [{begin}, {end}]")

        return cls(begin.begin, end.end)

    @classmethod
    def from_year(cls, year: Year) -> TimeRange:
        return cls(year.begin, year.end)

    @classmethod
    def from_years(cls, begin: Year, end: Year) -> TimeRange:
        if begin > end:
            raise ValueError(f"Begin year > end year [{begin}, {end}]")

        return cls(begin.begin, end.end)

    @classmethod
    def today(cls) -> TimeRange:
        return cls.from_day(Day.today())
