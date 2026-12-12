# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.asset.perpetual import Perpetual
from avin.runtime.state.facade import State
from tests._factories.account import make_account, make_position
from tests._factories.instrument import make_perp_info
from tests._factories.order import make_market_order


def test_state_protects_assets_with_active_position_or_order() -> None:
    btc = Perpetual(make_perp_info("BTCUSDT"))
    eth = Perpetual(make_perp_info("ETHUSDT"))
    sol = Perpetual(make_perp_info("SOLUSDT"))
    xrp = Perpetual(make_perp_info("XRPUSDT"))

    acc = make_account("Main")
    acc.set_position(make_position(btc.iid))
    acc.set_order(make_market_order(eth.iid))

    evicted: list[str] = []
    state = State(
        max_assets=3,
        account=acc,
        on_asset_evict=lambda iid, _: evicted.append(str(iid)),
    )

    state.asset.put(btc)
    state.asset.put(eth)
    state.asset.put(sol)

    # При добавлении XRP старейшие BTC (позиция) и ETH (ордер)
    # защищены -> вытеснится SOL
    state.asset.put(xrp)
    assert evicted == [str(sol.iid)]
    assert btc.iid in state.asset
    assert eth.iid in state.asset
    assert xrp.iid in state.asset

    state.clear()
    assert len(state.asset) == 0
    assert state.account.current is None
