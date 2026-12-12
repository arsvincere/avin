# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.time.day import Day
from avin.domain.time.time import DAY, HOUR, Time
from avin.domain.time.year import Year


def test_day_creation_and_properties() -> None:
    begin = Time.from_str("2026-03-15")
    d = Day(begin)

    assert d.begin == begin
    assert d.end == Time.from_str("2026-03-16")
    assert d.end.ts - d.begin.ts == DAY
    assert d.year == Year(2026)
    assert d.key() == "2026-03-15"
    assert str(d) == "2026-03-15"


def test_day_epoch_zero_is_valid() -> None:
    d = Day(Time(0))
    assert d.key() == "1970-01-01"
    assert d.end == Time(DAY)
    assert d.year == Year(1970)


@pytest.mark.parametrize("bad_ts", [-DAY, -1, 1, HOUR, DAY - 1])
def test_day_unaligned_or_negative_raises_value_error(bad_ts: int) -> None:
    with pytest.raises(
        ValueError, match="Day begin must be aligned to UTC midnight"
    ):
        Day(Time(bad_ts))


def test_day_next_and_prev() -> None:
    d = Day.from_key("2026-01-01")
    assert d.next() == Day.from_key("2026-01-02")
    assert d.prev() == Day.from_key("2025-12-31")
    assert d.next().prev() == d


def test_day_ordering_equality_and_immutability() -> None:
    d1 = Day.from_key("2026-01-01")
    d2 = Day.from_key("2026-01-01")
    d3 = Day.from_key("2026-01-02")

    assert d1 == d2
    assert d1 < d3
    assert d1 <= d2 <= d3
    assert d3 > d1
    assert len({d1, d2, d3}) == 2

    with pytest.raises(AttributeError):
        d1.begin = Time(DAY)  # type: ignore[misc]


@pytest.mark.parametrize(
    ("raw", "expected_key"),
    [
        ("2026-01-01", "2026-01-01"),
        ("  2024-02-29 \n\t ", "2024-02-29"),
        ("1970-01-01", "1970-01-01"),
    ],
)
def test_day_from_key_and_from_str_valid(raw: str, expected_key: str) -> None:
    d_key = Day.from_key(raw)
    d_str = Day.from_str(raw)

    assert d_key == d_str
    assert d_key.key() == expected_key


@pytest.mark.parametrize(
    "invalid",
    [
        "",
        "   ",
        "2026/01/01",
        "01-01-2026",
        "2026-02-29",
        "2026-13-01",
        "2026-01-01 00:00",
    ],
)
def test_day_from_key_invalid_raises_value_error(invalid: str) -> None:
    with pytest.raises(ValueError, match="Invalid day key"):
        Day.from_key(invalid)


@pytest.mark.parametrize(
    ("raw_time", "expected_key"),
    [
        ("1970-01-01 00:00:00", "1970-01-01"),
        ("2026-06-15 00:00:00", "2026-06-15"),
        ("2026-06-15 12:34:56", "2026-06-15"),
        ("2026-06-15 23:59:59", "2026-06-15"),
    ],
)
def test_day_from_time_valid(raw_time: str, expected_key: str) -> None:
    t = Time.from_str(raw_time)
    assert Day.from_time(t) == Day.from_key(expected_key)


def test_day_from_time_before_epoch_raises_value_error() -> None:
    with pytest.raises(ValueError, match="Day cannot be before 1970-01-01"):
        Day.from_time(Time(-1))
