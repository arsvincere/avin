# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.chart.bar import Bar
from avin.domain.data.bar_pack import BarPack
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from tests._factories.market import make_bar
from tests._factories.time import make_time


def test_valid_pack() -> None:
    tf = TimeFrame.M1
    year = Year(2026)
    bars = [
        make_bar("2026-01-01 10:00"),
        make_bar("2026-01-01 10:01"),
        make_bar("2026-01-01 10:02"),
    ]

    pack = BarPack(tf, year, bars)

    assert pack.tf is TimeFrame.M1
    assert pack.year == Year(2026)
    assert pack.time_range == TimeRange(
        make_time("2026-01-01 10:00"),
        make_time("2026-01-01 10:03"),
    )
    assert len(pack) == 3
    assert pack.bars == bars
    assert list(pack) == bars
    assert str(pack) == "BarPack(1M, 2026, len=3)"


def test_reject_empty_pack() -> None:
    with pytest.raises(ValueError, match="BarPack cannot be empty"):
        BarPack(TimeFrame.M1, Year(2026), [])


def test_bars_returns_defensive_copy() -> None:
    bars = [make_bar("2026-01-01 10:00")]
    pack = BarPack(TimeFrame.M1, Year(2026), bars)

    copied = pack.bars
    copied.clear()

    assert len(pack) == 1


def test_reject_unsorted_bars() -> None:
    bars = [
        make_bar("2026-01-01 10:00"),
        make_bar("2026-01-01 10:02"),
        make_bar("2026-01-01 10:01"),
    ]

    with pytest.raises(ValueError, match="Bars must be sorted by time"):
        BarPack(TimeFrame.M1, Year(2026), bars)


def test_reject_duplicate_times() -> None:
    bars = [
        make_bar("2026-01-01 10:00"),
        make_bar("2026-01-01 10:01"),
        make_bar("2026-01-01 10:01"),
    ]

    with pytest.raises(ValueError, match="Bars contain duplicate times"):
        BarPack(TimeFrame.M1, Year(2026), bars)


@pytest.mark.parametrize(
    "bad_time",
    [
        "2025-12-31 23:59",
        "2027-01-01 00:00",
    ],
)
def test_reject_bar_outside_year(bad_time: str) -> None:
    bars = [make_bar(bad_time)]

    with pytest.raises(ValueError, match="is outside year 2026"):
        BarPack(TimeFrame.M1, Year(2026), bars)


def test_reject_misaligned_time() -> None:
    bars = [
        make_bar("2026-01-01 10:00"),
        make_bar("2026-01-01 10:01:30"),
        make_bar("2026-01-01 10:02"),
    ]

    with pytest.raises(ValueError, match="not aligned to timeframe"):
        BarPack(TimeFrame.M1, Year(2026), bars)


@pytest.mark.parametrize(
    ("bar", "match"),
    [
        (
            Bar(
                Time.from_str("2026-01-01 10:00"),
                float("nan"),
                11.0,
                9.0,
                10.5,
                100.0,
            ),
            "must be finite",
        ),
        (
            Bar(
                Time.from_str("2026-01-01 10:00"),
                12.0,
                11.0,
                9.0,
                10.5,
                100.0,
            ),
            "Bar open is outside range",
        ),
        (
            Bar(
                Time.from_str("2026-01-01 10:00"),
                10.0,
                11.0,
                9.0,
                8.5,
                100.0,
            ),
            "Bar close is outside range",
        ),
        (
            Bar(
                Time.from_str("2026-01-01 10:00"),
                10.0,
                11.0,
                9.0,
                10.5,
                -1.0,
            ),
            "Bar volume is negative",
        ),
    ],
)
def test_reject_invalid_ohlcv(bar: Bar, match: str) -> None:
    with pytest.raises(ValueError, match=match):
        BarPack(TimeFrame.M1, Year(2026), [bar])


def test_from_bars_empty_and_multi_year() -> None:
    assert BarPack.from_bars(TimeFrame.H1, []) == []

    b_2024 = make_bar("2024-12-31 23:00")
    b_2026_1 = make_bar("2026-01-01 00:00")
    b_2026_2 = make_bar("2026-01-01 01:00")

    # 2025 год пропущен — проверяем ветку `if not year_bars: continue`
    packs = BarPack.from_bars(TimeFrame.H1, [b_2024, b_2026_1, b_2026_2])

    assert len(packs) == 2
    assert packs[0].year == Year(2024)
    assert packs[0].bars == [b_2024]
    assert packs[1].year == Year(2026)
    assert packs[1].bars == [b_2026_1, b_2026_2]
