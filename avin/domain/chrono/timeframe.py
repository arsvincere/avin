# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import enum
from datetime import timedelta as TimeDelta

from avin.domain.chrono.time import Time


class TimeFrame(enum.Enum):
    M1 = "1M"
    M5 = "5M"
    M10 = "10M"
    M15 = "15M"

    H1 = "1H"
    H4 = "4H"

    DAY = "D"
    WEEK = "W"
    MONTH = "M"

    def __str__(self) -> str:
        return self.value

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, TimeFrame):
            return NotImplemented

        return _ORDER[self] < _ORDER[other]

    def __le__(self, other: object) -> bool:
        if not isinstance(other, TimeFrame):
            return NotImplemented

        return _ORDER[self] <= _ORDER[other]

    def __gt__(self, other: object) -> bool:
        if not isinstance(other, TimeFrame):
            return NotImplemented

        return _ORDER[self] > _ORDER[other]

    def __ge__(self, other: object) -> bool:
        if not isinstance(other, TimeFrame):
            return NotImplemented

        return _ORDER[self] >= _ORDER[other]

    @property
    def timedelta(self) -> TimeDelta:
        match self:
            case TimeFrame.M1:
                return TimeDelta(seconds=60)
            case TimeFrame.M5:
                return TimeDelta(seconds=300)
            case TimeFrame.M10:
                return TimeDelta(seconds=600)
            case TimeFrame.M15:
                return TimeDelta(seconds=900)
            case TimeFrame.H1:
                return TimeDelta(seconds=3_600)
            case TimeFrame.H4:
                return TimeDelta(seconds=14_400)
            case TimeFrame.DAY:
                return TimeDelta(seconds=86_400)
            case TimeFrame.WEEK:
                return TimeDelta(seconds=604_800)
            case TimeFrame.MONTH:
                raise ValueError("MONTH has no fixed timedelta")

    @property
    def seconds(self) -> int:
        return int(self.timedelta.total_seconds())

    @property
    def nanos(self) -> int:
        return int(self.timedelta.total_seconds()) * 1_000_000_000

    def key(self) -> str:
        return self.value.lower()

    def begin_frame(self, time: Time) -> Time:
        if self is TimeFrame.WEEK:
            dt = time.dt().replace(hour=0, minute=0, second=0, microsecond=0)
            monday = dt - TimeDelta(days=dt.weekday())
            return Time.from_dt(monday)

        if self is TimeFrame.MONTH:
            first_day = time.dt().replace(
                day=1, hour=0, minute=0, second=0, microsecond=0
            )
            return Time.from_dt(first_day)

        step = self.nanos

        return Time((time.ts // step) * step)

    def end_frame(self, time: Time) -> Time:
        begin = self.begin_frame(time)

        if self is TimeFrame.MONTH:
            dt = begin.dt()
            if dt.month == 12:
                next_month = dt.replace(year=dt.year + 1, month=1)
            else:
                next_month = dt.replace(month=dt.month + 1)
            return Time.from_dt(next_month)

        return Time(begin.ts + self.nanos)

    @classmethod
    def from_key(cls, key: str) -> TimeFrame:
        normalized = key.strip().lower()
        for member in cls:
            if member.key() == normalized:
                return member

        raise ValueError(
            f"Unknown TimeFrame '{key}'. "
            f"Available: {', '.join(tf.value for tf in cls)}"
        )


_ORDER: dict[TimeFrame, int] = {
    TimeFrame.M1: 1,
    TimeFrame.M5: 2,
    TimeFrame.M10: 3,
    TimeFrame.M15: 4,
    TimeFrame.H1: 5,
    TimeFrame.H4: 6,
    TimeFrame.DAY: 7,
    TimeFrame.WEEK: 8,
    TimeFrame.MONTH: 9,
}
