# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.time.time import MILLI, Time
from avin.domain.time.timeframe import TimeFrame


class TimeMapper:
    @staticmethod
    def to_bybit_time(time: Time) -> int:
        return time.ts // MILLI

    @staticmethod
    def from_bybit_time(ms: int | str) -> Time:
        return Time(int(ms) * MILLI)

    @staticmethod
    def to_bybit_tf(tf: TimeFrame) -> str:
        interval = _TO_BYBIT_TF.get(tf)
        if interval is None:
            raise ValueError(f"Unsupported Bybit timeframe: {tf}")

        return interval

    @staticmethod
    def from_bybit_tf(interval: str) -> TimeFrame:
        tf = _FROM_BYBIT_TF.get(interval)
        if tf is None:
            raise ValueError(f"Unknown Bybit interval: {interval}")

        return tf


_TO_BYBIT_TF: dict[TimeFrame, str] = {
    TimeFrame.M1: "1",
    TimeFrame.M5: "5",
    TimeFrame.M15: "15",
    TimeFrame.H1: "60",
    TimeFrame.H4: "240",
    TimeFrame.DAY: "D",
    TimeFrame.WEEK: "W",
    TimeFrame.MONTH: "M",
}

_FROM_BYBIT_TF: dict[str, TimeFrame] = {
    "1": TimeFrame.M1,
    "5": TimeFrame.M5,
    "15": TimeFrame.M15,
    "60": TimeFrame.H1,
    "240": TimeFrame.H4,
    "D": TimeFrame.DAY,
    "W": TimeFrame.WEEK,
    "M": TimeFrame.MONTH,
}
