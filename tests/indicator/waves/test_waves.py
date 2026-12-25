# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart
from avin.domain.time.time import Time
from avin.domain.time.timeframe import TimeFrame
from avin.indicator.waves.extremum_kind import ExtremumKind
from avin.indicator.waves.rank import Rank
from avin.indicator.waves.trend_kind import TrendKind
from avin.indicator.waves.waves import Waves
from tests._dataset import btcusdt


def _make_bars(
    ohlc: list[tuple[float, float, float, float]],
) -> list[Bar]:
    base = Time.from_str("2026-01-10 00:00").ts
    step = TimeFrame.H1.nanos
    return [
        Bar(
            t=Time(base + i * step),
            o=o,
            h=h,
            l=low,
            c=c,
            v=float(10 + i),
        )
        for i, (o, h, low, c) in enumerate(ohlc)
    ]


def test_waves_empty_chart_and_bounds() -> None:
    chart = Chart(btcusdt.PERPETUAL_SYMBOL, TimeFrame.H1, [])
    waves = Waves(chart)

    assert waves.name == "Waves"
    assert waves.extr(Rank.R0) is None
    assert waves.extr(Rank.R0, -1) is None
    assert waves.trend(Rank.R0) is None
    assert waves.trend(Rank.R0, -1) is None
    assert waves.extrs(Rank.R0) == []
    assert waves.trends(Rank.R0) == []


def test_waves_initial_bear_bar_and_r0_extrema_and_trends() -> None:
    # First bar is bearish (c < o) -> starts with MIN at low=95.
    # Bar 1 makes lower low=90 (updates current MIN).
    # Bar 2 fails to make lower low -> commits MIN(90), opens MAX(105).
    # Bar 3 makes higher high=112 (updates current MAX).
    # Bar 4 fails to make higher high -> commits MAX(112), opens MIN(98).
    bars = _make_bars(
        [
            (100.0, 102.0, 95.0, 96.0),
            (96.0, 98.0, 90.0, 92.0),
            (92.0, 105.0, 91.0, 104.0),
            (104.0, 112.0, 103.0, 110.0),
            (110.0, 111.0, 98.0, 99.0),
        ]
    )
    chart = Chart(btcusdt.PERPETUAL_SYMBOL, TimeFrame.H1, bars)
    waves = Waves(chart)

    cur = waves.extr(Rank.R0, 0)
    prev_max = waves.extr(Rank.R0, 1)
    prev_min = waves.extr(Rank.R0, 2)
    assert cur is not None
    assert cur.kind is ExtremumKind.MIN and cur.price == 98.0
    assert prev_max is not None
    assert prev_max.kind is ExtremumKind.MAX and prev_max.price == 112.0
    assert prev_min is not None
    assert prev_min.kind is ExtremumKind.MIN and prev_min.price == 90.0
    assert waves.extr(Rank.R0, 3) is None

    closed_extrs = waves.extrs(Rank.R0)
    assert [(e.kind, e.price) for e in closed_extrs] == [
        (ExtremumKind.MIN, 90.0),
        (ExtremumKind.MAX, 112.0),
    ]

    closed_trends = waves.trends(Rank.R0)
    assert len(closed_trends) == 1
    t_r0 = closed_trends[0]
    assert t_r0.kind is TrendKind.BULL
    assert t_r0.begin.price == 90.0
    assert t_r0.end.price == 112.0
    assert t_r0.length == 3
    assert t_r0.vol == pytest.approx(11.0 + 12.0 + 13.0)

    active_t = waves.trend(Rank.R0, 0)
    assert active_t is not None
    assert active_t.kind is TrendKind.BEAR
    assert waves.trend(Rank.R0, 1) == t_r0
    assert waves.trend(Rank.R0, 2) is None

    with pytest.raises(ValueError, match="no child trends"):
        waves.sub_trends(t_r0)
    with pytest.raises(ValueError, match="no sub-moves"):
        waves.waves(t_r0)


def test_waves_hierarchy_sub_trends_waves_count_and_live_updates() -> None:
    all_bars = btcusdt.bars(TimeFrame.H1)
    chart = Chart(btcusdt.PERPETUAL_SYMBOL, TimeFrame.H1, all_bars[:140])
    waves = Waves(chart)

    for bar in all_bars[140:]:
        chart.add(bar)

    r1_trends = waves.trends(Rank.R1)
    assert len(r1_trends) >= 2

    for t in r1_trends:
        children = waves.sub_trends(t)
        w_count = waves.waves(t)
        assert len(children) >= 1
        assert children[0].begin.idx == t.begin.idx
        assert children[-1].end.idx == t.end.idx
        assert w_count == (len(children) + 1) // 2
        assert w_count >= 1

    assert len(waves.extrs(Rank.R2)) >= 2
    assert len(waves.trends(Rank.R2)) >= 1
