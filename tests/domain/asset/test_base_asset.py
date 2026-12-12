# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.asset.base_asset import BaseAsset
from avin.domain.asset.perpetual import Perpetual
from avin.domain.asset.spot import Spot
from avin.domain.chart.chart import Chart
from avin.domain.data.provider import Provider
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from tests._factories.instrument import (
    make_iid,
    make_perp_info,
    make_spot_info,
)
from tests._factories.market import make_bars, make_chart, make_tick
from tests._factories.time import make_range


class _FakeLoader:
    def __init__(self, chart_h1: Chart, chart_m5: Chart) -> None:
        self._chart_h1 = chart_h1
        self._chart_m5 = chart_m5
        self.chart_calls: list[tuple[TimeFrame, int]] = []
        self.range_calls: list[tuple[TimeFrame, TimeRange]] = []

    def load_chart(self, tf: TimeFrame, bars: int) -> Chart:
        self.chart_calls.append((tf, bars))
        return self._chart_h1 if tf is TimeFrame.H1 else self._chart_m5

    def load_chart_days(self, tf: TimeFrame, days: int) -> Chart:
        return self._chart_h1

    def load_chart_range(self, tf: TimeFrame, tr: TimeRange) -> Chart:
        self.range_calls.append((tf, tr))
        return self._chart_h1 if tf is TimeFrame.H1 else self._chart_m5

    def load_ticks(self, ticks: int) -> list[Tick]:
        return [make_tick()]

    def load_ticks_days(self, days: int) -> list[Tick]:
        return [make_tick()]

    def load_ticks_range(self, tr: TimeRange) -> list[Tick]:
        return [make_tick()]


def test_base_asset_cannot_be_instantiated() -> None:
    with pytest.raises(TypeError):
        BaseAsset(make_perp_info())  # type: ignore[abstract]


def test_base_asset_properties_and_str() -> None:
    info = make_perp_info("BTCUSDT", name="Bitcoin Perp")
    asset = Perpetual(info)

    assert str(asset) == "BYBIT.PERPETUAL.BTCUSDT"
    assert asset.info is info
    assert asset.provider is Provider.BYBIT
    assert asset.iid == make_iid("BYBIT.PERPETUAL.BTCUSDT")
    assert asset.exchange is Exchange.BYBIT
    assert asset.category is Category.PERPETUAL
    assert asset.ticker == Ticker("BTCUSDT")
    assert asset.name == "Bitcoin Perp"
    assert asset.currency == "USDT"
    assert asset.price_step == Price(0.1)
    assert asset.quantity_step == Quantity(0.001)


def test_base_asset_equality_and_hash() -> None:
    p1 = Perpetual(make_perp_info("BTCUSDT"))
    p2 = Perpetual(make_perp_info("BTCUSDT"))
    spot = Spot(make_spot_info("BTCUSDT"))

    assert p1 == p2
    assert hash(p1) == hash(p2)
    assert p1 != spot
    assert p1 != "BYBIT.PERPETUAL.BTCUSDT"
    assert len({p1, p2, spot}) == 2


def test_base_asset_set_chart_and_cache_lookup() -> None:
    asset = Perpetual(make_perp_info("BTCUSDT"))
    chart_h1 = make_chart(
        make_bars(2),
        iid="BYBIT.PERPETUAL.BTCUSDT",
        tf=TimeFrame.H1,
    )

    assert asset.has_chart(TimeFrame.H1) is False
    assert asset.chart(TimeFrame.H1) is None
    assert asset.charts == {}

    asset.set_chart(chart_h1)

    assert asset.has_chart(TimeFrame.H1) is True
    assert asset.chart(TimeFrame.H1) is chart_h1
    assert asset.charts == {TimeFrame.H1: chart_h1}

    # Проверка защитной копии словаря charts
    copied = asset.charts
    copied.clear()
    assert asset.has_chart(TimeFrame.H1) is True

    wrong_chart = make_chart(iid="BYBIT.SPOT.BTCUSDT", tf=TimeFrame.H1)
    with pytest.raises(ValueError, match="does not match asset iid"):
        asset.set_chart(wrong_chart)


def test_base_asset_loads_charts_via_loader() -> None:
    chart_h1 = make_chart(
        make_bars(2),
        iid="BYBIT.PERPETUAL.BTCUSDT",
        tf=TimeFrame.H1,
    )
    chart_m5 = make_chart(
        make_bars(2),
        iid="BYBIT.PERPETUAL.BTCUSDT",
        tf=TimeFrame.M5,
    )
    loader = _FakeLoader(chart_h1, chart_m5)
    asset = Perpetual(make_perp_info("BTCUSDT"), loader=loader)

    loaded = asset.load_chart(TimeFrame.H1, bars_count=50)
    assert loaded is chart_h1
    assert loader.chart_calls == [(TimeFrame.H1, 50)]
    assert asset.chart(TimeFrame.H1) is chart_h1

    tr = make_range("2026-01-01 00:00:00", "2026-01-01 12:00:00")
    loaded_range = asset.load_chart_range(TimeFrame.M5, tr)
    assert loaded_range is chart_m5
    assert loader.range_calls == [(TimeFrame.M5, tr)]
    assert asset.chart(TimeFrame.M5) is chart_m5


def test_base_asset_missing_loader_raises_runtime_error() -> None:
    asset = Perpetual(make_perp_info("BTCUSDT"))
    tr = make_range("2026-01-01 00:00:00", "2026-01-01 12:00:00")

    with pytest.raises(RuntimeError, match="Loader is not configured"):
        asset.load_chart(TimeFrame.H1, bars_count=10)

    with pytest.raises(RuntimeError, match="Loader is not configured"):
        asset.load_chart_range(TimeFrame.H1, tr)
