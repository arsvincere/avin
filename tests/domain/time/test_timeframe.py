# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from datetime import timedelta as TimeDelta

import pytest
from avin.domain.time.time import Time
from avin.domain.time.timeframe import TimeFrame


@pytest.mark.parametrize(
    ("tf", "expected_str", "expected_key"),
    [
        (TimeFrame.M1, "1M", "1m"),
        (TimeFrame.M5, "5M", "5m"),
        (TimeFrame.M10, "10M", "10m"),
        (TimeFrame.M15, "15M", "15m"),
        (TimeFrame.H1, "1H", "1h"),
        (TimeFrame.H4, "4H", "4h"),
        (TimeFrame.DAY, "D", "d"),
        (TimeFrame.WEEK, "W", "w"),
        (TimeFrame.MONTH, "M", "m"),
    ],
)
def test_str_and_key(
    tf: TimeFrame, expected_str: str, expected_key: str
) -> None:
    assert str(tf) == expected_str
    assert tf.key() == expected_key
    assert TimeFrame.from_key(expected_key) is tf


def test_all_members_covered() -> None:
    assert len(TimeFrame) == 9


@pytest.mark.parametrize(
    ("tf", "expected_seconds"),
    [
        (TimeFrame.M1, 60),
        (TimeFrame.M5, 300),
        (TimeFrame.M10, 600),
        (TimeFrame.M15, 900),
        (TimeFrame.H1, 3_600),
        (TimeFrame.H4, 14_400),
        (TimeFrame.DAY, 86_400),
        (TimeFrame.WEEK, 604_800),
    ],
)
def test_timedelta_seconds_and_nanos(
    tf: TimeFrame, expected_seconds: int
) -> None:
    assert tf.timedelta == TimeDelta(seconds=expected_seconds)
    assert tf.seconds == expected_seconds
    assert tf.nanos == expected_seconds * 1_000_000_000


def test_month_fixed_duration_properties_raise_value_error() -> None:
    with pytest.raises(ValueError, match="MONTH has no fixed timedelta"):
        _ = TimeFrame.MONTH.timedelta

    with pytest.raises(ValueError, match="MONTH has no fixed timedelta"):
        _ = TimeFrame.MONTH.seconds

    with pytest.raises(ValueError, match="MONTH has no fixed timedelta"):
        _ = TimeFrame.MONTH.nanos


@pytest.mark.parametrize(
    ("tf", "raw_time", "expected_begin", "expected_end"),
    [
        (
            TimeFrame.M1,
            "2026-01-01 12:34:45",
            "2026-01-01 12:34",
            "2026-01-01 12:35",
        ),
        (
            TimeFrame.M5,
            "2026-01-01 12:35:00",
            "2026-01-01 12:35",
            "2026-01-01 12:40",
        ),
        (
            TimeFrame.M10,
            "2026-01-01 12:39:59",
            "2026-01-01 12:30",
            "2026-01-01 12:40",
        ),
        (
            TimeFrame.M15,
            "2026-01-01 12:44:00",
            "2026-01-01 12:30",
            "2026-01-01 12:45",
        ),
        (
            TimeFrame.H1,
            "2026-01-01 15:59:59",
            "2026-01-01 15:00",
            "2026-01-01 16:00",
        ),
        (
            TimeFrame.H4,
            "2026-01-01 07:12:00",
            "2026-01-01 04:00",
            "2026-01-01 08:00",
        ),
        (
            TimeFrame.DAY,
            "2026-01-01 23:59:59",
            "2026-01-01",
            "2026-01-02",
        ),
        (
            TimeFrame.WEEK,
            "2026-11-22 13:05:00",
            "2026-11-16",
            "2026-11-23",
        ),
        (
            TimeFrame.WEEK,
            "2026-11-16 00:00:00",
            "2026-11-16",
            "2026-11-23",
        ),
        (
            TimeFrame.MONTH,
            "2026-05-18 14:20:00",
            "2026-05-01",
            "2026-06-01",
        ),
        (
            TimeFrame.MONTH,
            "2024-02-29 23:59:59",
            "2024-02-01",
            "2024-03-01",
        ),
        (
            TimeFrame.MONTH,
            "2026-12-31 18:00:00",
            "2026-12-01",
            "2027-01-01",
        ),
    ],
)
def test_begin_and_end_frame(
    tf: TimeFrame,
    raw_time: str,
    expected_begin: str,
    expected_end: str,
) -> None:
    t = Time.from_str(raw_time)
    assert tf.begin_frame(t) == Time.from_str(expected_begin)
    assert tf.end_frame(t) == Time.from_str(expected_end)


@pytest.mark.parametrize("tf", list(TimeFrame))
def test_frame_contains_original_time(tf: TimeFrame) -> None:
    t = Time.from_str("2026-11-22 13:05:30")
    begin = tf.begin_frame(t)
    end = tf.end_frame(t)

    assert begin <= t < end


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1m", TimeFrame.M1),
        ("1M", TimeFrame.M1),
        ("  4h \n\t ", TimeFrame.H4),
        ("d", TimeFrame.DAY),
        ("W", TimeFrame.WEEK),
        ("m", TimeFrame.MONTH),
        ("M", TimeFrame.MONTH),
    ],
)
def test_from_key_valid(raw: str, expected: TimeFrame) -> None:
    assert TimeFrame.from_key(raw) is expected


@pytest.mark.parametrize(
    "invalid_key", ["", "   ", "2m", "1d", "1w", "1mo", "unknown"]
)
def test_from_key_unknown_raises_value_error(invalid_key: str) -> None:
    with pytest.raises(
        ValueError, match=f"Unknown TimeFrame '{invalid_key}'"
    ):
        TimeFrame.from_key(invalid_key)


def test_ordering_comparisons() -> None:
    assert TimeFrame.M1 < TimeFrame.M5
    assert TimeFrame.M5 <= TimeFrame.M5
    assert TimeFrame.H4 > TimeFrame.H1
    assert TimeFrame.MONTH >= TimeFrame.WEEK
    assert not (TimeFrame.DAY < TimeFrame.H1)
    assert not (TimeFrame.DAY <= TimeFrame.H1)
    assert not (TimeFrame.M1 > TimeFrame.M5)
    assert not (TimeFrame.M1 >= TimeFrame.M5)

    with pytest.raises(TypeError):
        _ = TimeFrame.M1 < "1m"  # type: ignore[operator]
    with pytest.raises(TypeError):
        _ = TimeFrame.M1 <= "1m"  # type: ignore[operator]
    with pytest.raises(TypeError):
        _ = TimeFrame.M1 > "1m"  # type: ignore[operator]
    with pytest.raises(TypeError):
        _ = TimeFrame.M1 >= "1m"  # type: ignore[operator]
