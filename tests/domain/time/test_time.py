# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from datetime import UTC, timedelta, timezone
from datetime import datetime as DateTime

import pytest
from avin.domain.time.time import Time


def test_creation_and_epoch() -> None:
    t = Time(0)
    assert t.ts == 0
    assert t.dt() == DateTime(1970, 1, 1, 0, 0, 0, tzinfo=UTC)
    assert str(t) == "1970-01-01"


def test_ordering_equality_and_immutability() -> None:
    t1 = Time(1_000)
    t2 = Time(1_000)
    t3 = Time(2_000)

    assert t1 == t2
    assert t1 < t3
    assert t1 <= t2 <= t3
    assert t3 > t1
    assert len({t1, t2, t3}) == 2

    with pytest.raises(AttributeError):
        t1.ts = 5_000  # type: ignore[misc]


def test_dt_preserves_microseconds_without_float_loss() -> None:
    dt = DateTime(2026, 11, 21, 16, 44, 0, 654321, tzinfo=UTC)
    t = Time.from_dt(dt)

    assert t.ts == 1_795_279_440_654_321_000
    assert t.dt() == dt


def test_dt_truncates_sub_microsecond_nanos() -> None:
    t = Time(1_000_123_999)
    assert t.dt() == DateTime(1970, 1, 1, 0, 0, 1, 123, tzinfo=UTC)


def test_negative_timestamp_before_epoch() -> None:
    dt = DateTime(1969, 12, 31, 23, 59, 59, 500_000, tzinfo=UTC)
    t = Time.from_dt(dt)

    assert t.ts == -500_000_000
    assert t.dt() == dt


def test_now_returns_recent_utc_time() -> None:
    before = DateTime.now(UTC)
    now = Time.now()
    after = DateTime.now(UTC)

    assert isinstance(now, Time)
    assert before <= now.dt() <= after


@pytest.mark.parametrize(
    ("dt", "expected_str"),
    [
        (
            DateTime(2026, 1, 1, 12, 55, 30, 0, tzinfo=UTC),
            "2026-01-01 12:55:30",
        ),
        (
            DateTime(2026, 1, 1, 12, 55, 0, 0, tzinfo=UTC),
            "2026-01-01 12:55",
        ),
        (
            DateTime(2026, 1, 1, 0, 15, 0, 0, tzinfo=UTC),
            "2026-01-01 00:15",
        ),
        (
            DateTime(2026, 1, 1, 12, 0, 0, 0, tzinfo=UTC),
            "2026-01-01 12:00",
        ),
        (DateTime(2026, 1, 1, 0, 0, 0, 0, tzinfo=UTC), "2026-01-01"),
    ],
)
def test_str_adaptive_formatting(dt: DateTime, expected_str: str) -> None:
    t = Time.from_dt(dt)
    assert str(t) == expected_str
    assert Time.from_str(str(t)) == t


@pytest.mark.parametrize(
    ("raw", "expected_dt"),
    [
        (
            "2026-01-01 12:55:00",
            DateTime(2026, 1, 1, 12, 55, 0, tzinfo=UTC),
        ),
        ("2026-01-01 12:55", DateTime(2026, 1, 1, 12, 55, 0, tzinfo=UTC)),
        ("  2026-01-01 \n\t ", DateTime(2026, 1, 1, 0, 0, 0, tzinfo=UTC)),
    ],
)
def test_from_str_valid_formats(raw: str, expected_dt: DateTime) -> None:
    assert Time.from_str(raw) == Time.from_dt(expected_dt)


@pytest.mark.parametrize(
    "invalid_str",
    [
        "",
        "   ",
        "2026/01/01",
        "01-01-2026",
        "2026-01-01 12",
        "2026-01-01T12:55:00Z",
        "2026-02-30",
        "2026-01-01 25:00",
    ],
)
def test_from_str_invalid_raises_value_error(invalid_str: str) -> None:
    with pytest.raises(ValueError, match="Invalid time string"):
        Time.from_str(invalid_str)


@pytest.mark.parametrize(
    "non_utc_dt",
    [
        DateTime(2026, 1, 1, 12, 0, 0),
        DateTime(2026, 1, 1, 12, 0, 0, tzinfo=timezone(timedelta(hours=3))),
    ],
)
def test_from_dt_non_utc_raises_value_error(non_utc_dt: DateTime) -> None:
    with pytest.raises(ValueError, match="Expected UTC datetime"):
        Time.from_dt(non_utc_dt)
