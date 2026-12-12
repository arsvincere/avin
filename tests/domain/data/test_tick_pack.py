# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.data.tick_pack import TickPack
from avin.domain.footprint.tick import Tick
from avin.domain.market.side import Side
from avin.domain.time.day import Day
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from tests._factories.market import make_tick
from tests._factories.time import make_day


def test_valid_tick_pack() -> None:
    day = make_day("2026-01-01")
    t1 = make_tick("2026-01-01 10:00:00", price=100.0, qty=1.0)
    t2 = make_tick("2026-01-01 10:00:00", price=100.5, qty=2.0)
    t3 = make_tick("2026-01-01 15:30:00", price=101.0, qty=3.0)

    pack = TickPack(day, [t1, t2, t3])

    assert pack.day == day
    assert pack.time_range == TimeRange.from_day(day)
    assert len(pack) == 3
    assert pack.ticks == [t1, t2, t3]
    assert list(pack) == [t1, t2, t3]
    assert str(pack) == "TickPack(2026-01-01, len=3)"


def test_reject_empty_tick_pack() -> None:
    with pytest.raises(ValueError, match="TickPack cannot be empty"):
        TickPack(make_day("2026-01-01"), [])


def test_ticks_returns_defensive_copy() -> None:
    pack = TickPack(
        make_day("2026-01-01"),
        [make_tick("2026-01-01 10:00:00")],
    )

    copied = pack.ticks
    copied.clear()

    assert len(pack) == 1


def test_reject_unsorted_ticks() -> None:
    ticks = [
        make_tick("2026-01-01 10:00:02"),
        make_tick("2026-01-01 10:00:01"),
    ]

    with pytest.raises(ValueError, match="Ticks must be sorted by time"):
        TickPack(make_day("2026-01-01"), ticks)


@pytest.mark.parametrize(
    "bad_time",
    [
        "2025-12-31 23:59:59",
        "2026-01-02 00:00:00",
    ],
)
def test_reject_tick_outside_day(bad_time: str) -> None:
    with pytest.raises(ValueError, match="is outside day 2026-01-01"):
        TickPack(make_day("2026-01-01"), [make_tick(bad_time)])


@pytest.mark.parametrize(
    ("tick", "match"),
    [
        (
            Tick(
                Time.from_str("2026-01-01 10:00"),
                Side.BUY,
                float("nan"),
                1.0,
                100.0,
            ),
            "must be finite",
        ),
        (
            Tick(
                Time.from_str("2026-01-01 10:00"),
                Side.BUY,
                100.0,
                -1.0,
                100.0,
            ),
            "Tick qty cannot be negative",
        ),
        (
            Tick(
                Time.from_str("2026-01-01 10:00"), Side.BUY, 100.0, 1.0, -5.0
            ),
            "Tick amount cannot be negative",
        ),
    ],
)
def test_reject_invalid_tick_values(tick: Tick, match: str) -> None:
    with pytest.raises(ValueError, match=match):
        TickPack(make_day("2026-01-01"), [tick])


def test_from_ticks_empty_and_multi_day() -> None:
    assert TickPack.from_ticks([]) == []

    t_day1 = make_tick("2026-01-01 23:59:59")
    t_day3_1 = make_tick("2026-01-03 00:00:00")
    t_day3_2 = make_tick("2026-01-03 12:00:00")

    # 2026-01-02 пропущен — проверяем ветку `if not day_ticks: continue`
    packs = TickPack.from_ticks([t_day1, t_day3_1, t_day3_2])

    assert len(packs) == 2
    assert packs[0].day == Day.from_key("2026-01-01")
    assert packs[0].ticks == [t_day1]
    assert packs[1].day == Day.from_key("2026-01-03")
    assert packs[1].ticks == [t_day3_1, t_day3_2]
