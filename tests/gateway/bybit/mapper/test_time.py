# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.time.time import MILLI, Time
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.bybit.mapper.time import TimeMapper


def test_bybit_time_roundtrip() -> None:
    t = Time(1_700_000_123 * MILLI)
    ms = TimeMapper.to_bybit_time(t)
    assert ms == 1_700_000_123
    assert TimeMapper.from_bybit_time(ms) == t
    assert TimeMapper.from_bybit_time(str(ms)) == t


@pytest.mark.parametrize(
    ("tf", "interval"),
    [
        (TimeFrame.M1, "1"),
        (TimeFrame.M5, "5"),
        (TimeFrame.M15, "15"),
        (TimeFrame.H1, "60"),
        (TimeFrame.H4, "240"),
        (TimeFrame.DAY, "D"),
        (TimeFrame.WEEK, "W"),
        (TimeFrame.MONTH, "M"),
    ],
)
def test_bybit_tf_roundtrip(tf: TimeFrame, interval: str) -> None:
    assert TimeMapper.to_bybit_tf(tf) == interval
    assert TimeMapper.from_bybit_tf(interval) is tf


def test_bybit_tf_errors() -> None:
    with pytest.raises(ValueError, match="Unknown Bybit interval"):
        TimeMapper.from_bybit_tf("999")
