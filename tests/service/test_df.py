# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.market.side import Side
from avin.service.df import DfMapper
from tests._factories.market import make_bars, make_tick


def test_df_mapper_bars_roundtrip() -> None:
    empty_df = DfMapper.from_bars([])
    assert empty_df.is_empty()
    assert empty_df.schema == DfMapper.BAR_SCHEMA
    assert DfMapper.to_bars(empty_df) == []

    bars = make_bars(3)
    df = DfMapper.from_bars(bars)
    assert len(df) == 3
    assert df.schema == DfMapper.BAR_SCHEMA
    assert DfMapper.to_bars(df) == bars


def test_df_mapper_ticks_roundtrip() -> None:
    empty_df = DfMapper.from_ticks([])
    assert empty_df.is_empty()
    assert empty_df.schema == DfMapper.TICK_SCHEMA
    assert DfMapper.to_ticks(empty_df) == []

    ticks = [
        make_tick("2026-01-01 10:00:00", side=Side.BUY, price=100.0, qty=1.5),
        make_tick("2026-01-01 10:00:01", side=Side.SELL, price=99.5, qty=2.0),
    ]
    df = DfMapper.from_ticks(ticks)
    assert len(df) == 2
    assert df.schema == DfMapper.TICK_SCHEMA
    assert df["side"].to_list() == [1, -1]
    assert DfMapper.to_ticks(df) == ticks
