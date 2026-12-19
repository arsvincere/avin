# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.chart.bar import Bar
from avin.domain.market.price import Price
from avin.domain.market.price_range import PriceRange
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.indicator.waves.extremum import Extr
from avin.indicator.waves.extremum_kind import ExtremumKind
from avin.indicator.waves.rank import Rank
from avin.indicator.waves.trend import Trend
from avin.indicator.waves.trend_kind import TrendKind


def test_bull_trend_from_bars_and_metrics() -> None:
    t0 = Time.from_str("2026-01-10 10:00")
    t1 = Time.from_str("2026-01-10 11:00")
    t2 = Time.from_str("2026-01-10 12:00")
    t3 = Time.from_str("2026-01-10 13:00")

    e1 = Extr(t0, Rank.R2, ExtremumKind.MIN, 100.0, idx=0)
    e2 = Extr(t3, Rank.R1, ExtremumKind.MAX, 110.0, idx=3)
    bars = [
        Bar(t0, 101.0, 103.0, 100.0, 102.0, 10.0),
        Bar(t1, 102.0, 106.0, 101.0, 105.0, 20.0),
        Bar(t2, 105.0, 108.0, 104.0, 107.0, 30.0),
        Bar(t3, 107.0, 110.0, 106.0, 109.0, 40.0),
    ]

    trend = Trend.from_bars(e1, e2, bars)

    assert trend.kind is TrendKind.BULL
    assert trend.is_bull is True
    assert trend.is_bear is False
    assert trend.rank is Rank.R1
    assert trend.length == 4
    assert trend.vol == pytest.approx(100.0)
    assert trend.val == pytest.approx(
        10.0 * 102.0 + 20.0 * 105.0 + 30.0 * 107.0 + 40.0 * 109.0
    )
    assert trend.price_range == PriceRange(Price(100.0), Price(110.0))
    assert trend.time_range == TimeRange(t0, t3)
    assert trend.amp == pytest.approx(10.0)
    assert trend.amp_n == pytest.approx(0.10)
    assert trend.amp_p == 10.0
    assert trend.speed == pytest.approx(2.5)
    assert trend.speed_n == pytest.approx(0.025)
    assert trend.speed_p == 2.5
    assert str(trend) == (
        "Trend +10.0% / 4 = 2.5 "
        "[vol: 100.0 2026-01-10 10:00 -> 2026-01-10 13:00]"
    )


def test_bear_trend_from_bars() -> None:
    t0 = Time.from_str("2026-01-10 10:00")
    t1 = Time.from_str("2026-01-10 11:00")

    e1 = Extr(t0, Rank.R1, ExtremumKind.MAX, 200.0, idx=0)
    e2 = Extr(t1, Rank.R1, ExtremumKind.MIN, 180.0, idx=1)
    bars = [
        Bar(t0, 198.0, 200.0, 190.0, 192.0, 5.0),
        Bar(t1, 192.0, 193.0, 180.0, 182.0, 15.0),
    ]

    trend = Trend.from_bars(e1, e2, bars)

    assert trend.kind is TrendKind.BEAR
    assert trend.is_bear is True
    assert trend.is_bull is False
    assert trend.price_range == PriceRange(Price(180.0), Price(200.0))
    assert trend.amp == pytest.approx(20.0)
    assert trend.amp_p == 10.0
    assert trend.speed_p == 5.0
    assert str(trend).startswith("Trend -10.0% / 2 = 5.0 ")
