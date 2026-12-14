# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from datetime import UTC
from datetime import datetime as DateTime

import msgspec

from avin.domain.chrono.time import DAY, Time
from avin.domain.chrono.year import Year


class Day(msgspec.Struct, frozen=True, order=True):
    begin: Time

    def __post_init__(self) -> None:
        if self.begin.ts < 0 or self.begin.ts % DAY != 0:
            raise ValueError(
                f"Day begin must be aligned to UTC midnight, got {self.begin}"
            )

    def __str__(self) -> str:
        return self.key()

    @property
    def end(self) -> Time:
        return Time(self.begin.ts + DAY)

    @property
    def year(self) -> Year:
        return Year.from_time(self.begin)

    def next(self) -> Day:
        return Day(Time(self.begin.ts + DAY))

    def prev(self) -> Day:
        return Day(Time(self.begin.ts - DAY))

    def key(self) -> str:
        return self.begin.dt().strftime("%Y-%m-%d")

    @classmethod
    def from_key(cls, key: str) -> Day:
        normalized = key.strip()
        try:
            dt = DateTime.strptime(normalized, "%Y-%m-%d").replace(tzinfo=UTC)
        except ValueError as exc:
            raise ValueError(f"Invalid day key '{key}'") from exc

        return cls(Time.from_dt(dt))

    @classmethod
    def from_str(cls, s: str) -> Day:
        return cls.from_key(s)

    @classmethod
    def from_time(cls, time: Time) -> Day:
        if time.ts < 0:
            raise ValueError(f"Day cannot be before 1970-01-01, got {time}")

        return cls(Time((time.ts // DAY) * DAY))

    @classmethod
    def today(cls) -> Day:
        return cls.from_time(Time.now())
