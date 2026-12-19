# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import time
from datetime import UTC
from datetime import datetime as DateTime

import msgspec

NANO = 1
MICRO = 1_000
MILLI = 1_000_000
SECOND = 1_000_000_000
MINUTE = 60_000_000_000
HOUR = 3_600_000_000_000
DAY = 86_400_000_000_000


class Time(msgspec.Struct, frozen=True, order=True):
    ts: int

    def __str__(self) -> str:
        dt = self.dt()

        if dt.second:
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        if dt.hour or dt.minute:
            return dt.strftime("%Y-%m-%d %H:%M")

        return dt.strftime("%Y-%m-%d")

    def dt(self) -> DateTime:
        seconds, nanos = divmod(self.ts, SECOND)

        return DateTime.fromtimestamp(seconds, tz=UTC).replace(
            microsecond=nanos // MICRO
        )

    @classmethod
    def now(cls) -> Time:
        return cls(time.time_ns())

    @classmethod
    def from_str(cls, s: str) -> Time:
        normalized = s.strip()
        for fmt in _STR_FORMATS:
            try:
                dt = DateTime.strptime(normalized, fmt).replace(tzinfo=UTC)
                return cls.from_dt(dt)
            except ValueError:
                continue

        raise ValueError(
            f"Invalid time string '{s}'. "
            "Expected formats: "
            "YYYY-MM-DD HH:MM:SS, YYYY-MM-DD HH:MM, or YYYY-MM-DD"
        )

    @classmethod
    def from_dt(cls, dt: DateTime) -> Time:
        if dt.tzinfo != UTC:
            raise ValueError(f"Expected UTC datetime, got {dt.tzinfo}")

        delta = dt - _EPOCH
        seconds = delta.days * _SECONDS_PER_DAY + delta.seconds
        ts = seconds * SECOND + delta.microseconds * MICRO

        return cls(ts)


_EPOCH = DateTime(1970, 1, 1, tzinfo=UTC)
_SECONDS_PER_DAY = 86_400
_STR_FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
)
