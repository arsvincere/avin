# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.asset.perpetual import Perpetual
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.service.df import DfMapper
from avin.service.facade import Service
from avin.storage.data_key import DataKey
from avin.storage.facade import Storage
from avin.tool.analytics.bar.profiler import BarProfiler, _bar_feat_value
from avin.tool.analytics.bar.stat import BarFeat
from avin.tool.analytics.size import Size
from avin.tool.analytics.sz import Sz
from avin.workspace.root import Workspace
from tests._factories.instrument import make_perp_info
from tests._factories.market import make_bar
from tests._factories.time import make_range


def _bar_key(asset: Perpetual) -> DataKey:
    return DataKey(Provider.BYBIT, asset.iid, MarketData.BAR_1H, Year(2026))


def test_bar_profiler_validation_and_empty_volume(
    tmp_workspace: Workspace,
) -> None:
    svc = Service(tmp_workspace)
    profiler = BarProfiler(svc)
    asset = Perpetual(make_perp_info("BTCUSDT"))

    with pytest.raises(ValueError, match="'assets' must not be empty"):
        profiler.run([], [TimeFrame.H1], [BarFeat.RANGE])

    with pytest.raises(ValueError, match="'timeframes' must not be empty"):
        profiler.run([asset], [], [BarFeat.RANGE])

    with pytest.raises(ValueError, match="'feats' must not be empty"):
        profiler.run([asset], [TimeFrame.H1], [])

    # Сохраняем бары только с нулевым объёмом -> _profile_one
    # безопасно пропускает
    zero_vol_bars = [
        make_bar("2026-01-01 00:00:00", o=100.0, c=101.0, v=0.0),
        make_bar("2026-01-01 01:00:00", o=101.0, c=102.0, v=0.0),
    ]
    data_storage = Storage.market_data(tmp_workspace.dirs.market_data)
    data_storage.save_file(
        _bar_key(asset),
        DfMapper.from_bars(zero_vol_bars),
    )

    profiler.run(
        [asset],
        [TimeFrame.H1],
        [BarFeat.RANGE],
        time_range=make_range("2026-01-01 00:00:00", "2026-01-01 05:00:00"),
    )
    assert svc.analytics.is_exist(asset.info) is False


def test_bar_profiler_full_cycle_and_queries(
    tmp_workspace: Workspace,
) -> None:
    svc = Service(tmp_workspace)
    profiler = BarProfiler(svc)
    profiler.clear_cache()

    asset = Perpetual(make_perp_info("BTCUSDT"))
    bars = [
        make_bar(
            f"2026-01-01 {h:02d}:00:00",
            o=100.0,
            h=100.0 + (h + 1),
            l=100.0 - (h + 1) * 0.5,
            c=100.0 + (h + 1) * 0.5,
            v=10.0 * (h + 1),
        )
        for h in range(20)
    ]
    data_storage = Storage.market_data(tmp_workspace.dirs.market_data)
    data_storage.save_file(
        _bar_key(asset),
        DfMapper.from_bars(bars),
    )

    profiler.run([asset], [TimeFrame.H1], BarFeat.all())

    summary = profiler.summary(asset, TimeFrame.H1)
    assert summary.iid == asset.iid
    assert summary.tf is TimeFrame.H1
    assert summary.count == 20

    dist = profiler.dist(asset, TimeFrame.H1, BarFeat.RANGE)
    assert len(dist.vals) == 20

    size_bins = profiler.size_bins(asset, TimeFrame.H1, BarFeat.RANGE)
    sz_bins = profiler.sz_bins(asset, TimeFrame.H1, BarFeat.RANGE)
    assert size_bins == summary[BarFeat.RANGE].size_bins
    assert sz_bins == summary[BarFeat.RANGE].sz_bins

    small_bar = bars[0]
    big_bar = bars[-1]
    assert isinstance(
        profiler.size_of(asset, TimeFrame.H1, small_bar, BarFeat.RANGE), Size
    )
    assert (
        profiler.sz_of(asset, TimeFrame.H1, small_bar, BarFeat.RANGE)
        is Sz.XXS
    )
    assert (
        profiler.sz_of(asset, TimeFrame.H1, big_bar, BarFeat.RANGE) is Sz.XXL
    )

    profiler.clear_cache()


def test_bar_feat_value_all_features_and_zero_open() -> None:
    zero_bar = make_bar(
        "2026-01-01 00:00:00", o=0.0, h=10.0, l=0.0, c=5.0, v=100.0
    )
    for feat in BarFeat:
        assert _bar_feat_value(zero_bar, feat) == 0.0

    bar = make_bar(
        "2026-01-01 01:00:00",
        o=100.0,
        h=115.0,
        l=95.0,
        c=110.0,
        v=50.0,
    )
    assert _bar_feat_value(bar, BarFeat.RANGE) == pytest.approx(20.0)
    assert _bar_feat_value(bar, BarFeat.BODY) == pytest.approx(10.0)
    assert _bar_feat_value(bar, BarFeat.UPPER) == pytest.approx(5.0)
    assert _bar_feat_value(bar, BarFeat.LOWER) == pytest.approx(5.0)
    assert _bar_feat_value(bar, BarFeat.VOL) == pytest.approx(50.0)
    assert _bar_feat_value(bar, BarFeat.VAL) == pytest.approx(5500.0)
