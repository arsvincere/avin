# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.asset.any import AnyAsset
from avin.domain.asset.perpetual import Perpetual
from avin.domain.instrument.instrument_id import Symbol
from avin.domain.time.timeframe import TimeFrame
from avin.runtime.state.asset import AssetState
from tests._factories.instrument import make_perp_info, make_symbol
from tests._factories.market import make_bars, make_chart


def test_asset_state_crud_charts_and_eviction() -> None:
    evicted: list[tuple[Symbol, AnyAsset]] = []
    blocked_symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")

    state = AssetState(
        max_assets=2,
        on_evict=lambda symbol, asset: evicted.append((symbol, asset)),
        can_evict=lambda symbol, _asset: symbol != blocked_symbol,
    )

    btc = Perpetual(make_perp_info("BTCUSDT"))
    eth = Perpetual(make_perp_info("ETHUSDT"))
    sol = Perpetual(make_perp_info("SOLUSDT"))

    assert len(state) == 0
    assert btc.symbol not in state
    assert state.get(btc.symbol) is None
    assert state.chart(btc.symbol, TimeFrame.H1) is None

    with pytest.raises(LookupError, match="not found in state"):
        state.require(btc.symbol)

    chart_h1 = make_chart(make_bars(2), symbol=btc.symbol, tf=TimeFrame.H1)
    btc.set_chart(chart_h1)

    state.put(btc)
    state.put(eth)
    assert len(state) == 2
    assert btc.symbol in state
    assert state.require(btc.symbol) is btc
    assert state.list() == (eth, btc)
    assert state.chart(btc.symbol, TimeFrame.H1) is chart_h1
    assert state.chart(btc.symbol, TimeFrame.M5) is None

    # BTC защищён от вытеснения через can_evict -> вытеснится ETH
    state.put(sol)
    assert len(state) == 2
    assert btc.symbol in state
    assert eth.symbol not in state
    assert sol.symbol in state
    assert evicted == [(eth.symbol, eth)]

    state.clear()
    assert len(state) == 0
