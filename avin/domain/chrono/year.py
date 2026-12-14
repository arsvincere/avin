# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from datetime import UTC
from datetime import datetime as DateTime

import msgspec

from avin.domain.chrono.time import Time

_MIN_YEAR = 1970
_MAX_YEAR = 9998


class Year(msgspec.Struct, frozen=True, order=True):
    value: int

    def __post_init__(self) -> None:
        if not _MIN_YEAR <= self.value <= _MAX_YEAR:
            raise ValueError(
                f"Year must be in {_MIN_YEAR}..{_MAX_YEAR}, got {self.value}"
            )

    def __str__(self) -> str:
        return str(self.value)

    @property
    def begin(self) -> Time:
        return Time.from_dt(DateTime(self.value, 1, 1, tzinfo=UTC))

    @property
    def end(self) -> Time:
        return Time.from_dt(DateTime(self.value + 1, 1, 1, tzinfo=UTC))

    def key(self) -> str:
        return str(self.value)

    @classmethod
    def from_key(cls, key: str) -> Year:
        normalized = key.strip()
        if not normalized.isdigit():
            raise ValueError(f"Invalid year key '{key}'")

        return cls(int(normalized))

    @classmethod
    def from_time(cls, time: Time) -> Year:
        return cls(time.dt().year)
