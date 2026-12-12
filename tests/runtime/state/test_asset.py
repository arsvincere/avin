# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.asset.any import AnyAsset
from avin.domain.asset.perpetual import Perpetual
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.timeframe import TimeFrame
from avin.runtime.state.asset import AssetState
from tests._factories.instrument import make_iid, make_perp_info
from tests._factories.market import make_bars, make_chart


def test_asset_state_crud_charts_and_eviction() -> None:
    evicted: list[tuple[InstrumentId, AnyAsset]] = []
    blocked_iid = make_iid("BYBIT.PERPETUAL.BTCUSDT")

    state = AssetState(
        max_assets=2,
        on_evict=lambda iid, asset: evicted.append((iid, asset)),
        can_evict=lambda iid, _asset: iid != blocked_iid,
    )

    btc = Perpetual(make_perp_info("BTCUSDT"))
    eth = Perpetual(make_perp_info("ETHUSDT"))
    sol = Perpetual(make_perp_info("SOLUSDT"))

    assert len(state) == 0
    assert btc.iid not in state
    assert state.get(btc.iid) is None
    assert state.chart(btc.iid, TimeFrame.H1) is None

    with pytest.raises(LookupError, match="not found in state"):
        state.require(btc.iid)

    chart_h1 = make_chart(make_bars(2), iid=btc.iid, tf=TimeFrame.H1)
    btc.set_chart(chart_h1)

    state.put(btc)
    state.put(eth)
    assert len(state) == 2
    assert btc.iid in state
    assert state.require(btc.iid) is btc
    assert state.list() == (eth, btc)
    assert state.chart(btc.iid, TimeFrame.H1) is chart_h1
    assert state.chart(btc.iid, TimeFrame.M5) is None

    # BTC защищён от вытеснения через can_evict -> вытеснится ETH
    state.put(sol)
    assert len(state) == 2
    assert btc.iid in state
    assert eth.iid not in state
    assert sol.iid in state
    assert evicted == [(eth.iid, eth)]

    state.clear()
    assert len(state) == 0
