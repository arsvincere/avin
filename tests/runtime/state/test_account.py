# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.market.amount import Amount
from avin.domain.market.currency import Currency
from avin.domain.market.money import Money
from avin.runtime.state.account import AccountState
from tests._factories.account import make_account, make_position
from tests._factories.instrument import make_iid
from tests._factories.order import make_market_order


def test_account_state_when_empty() -> None:
    state = AccountState(None)
    iid = make_iid("BYBIT.PERPETUAL.BTCUSDT")
    order = make_market_order(iid)

    assert state.current is None
    with pytest.raises(RuntimeError, match="Active account is not set"):
        state.require()

    assert state.balance(Currency.USDT) == Money(Amount(0.0), Currency.USDT)
    assert state.balances() == ()
    assert state.position(iid) is None
    assert state.positions() == ()
    assert state.order(order.id) is None
    assert state.orders() == ()
    assert state.orders_for(iid) == ()


def test_account_state_with_active_account_and_clear() -> None:
    btc_iid = make_iid("BYBIT.PERPETUAL.BTCUSDT")
    eth_iid = make_iid("BYBIT.PERPETUAL.ETHUSDT")

    acc = make_account("Main", usdt=1000.0)
    btc_pos = make_position(btc_iid, qty=1.5, avg_price=50000.0)
    btc_order = make_market_order(btc_iid)
    eth_order = make_market_order(eth_iid)

    acc.set_position(btc_pos)
    acc.set_order(btc_order)
    acc.set_order(eth_order)

    state = AccountState(None)
    state.set(acc)

    assert state.current is acc
    assert state.require() is acc
    assert state.balance(Currency.USDT) == Money(
        Amount(1000.0), Currency.USDT
    )
    assert state.balances() == (Money(Amount(1000.0), Currency.USDT),)
    assert state.position(btc_iid) == btc_pos
    assert state.positions() == (btc_pos,)
    assert state.order(btc_order.id) == btc_order
    assert state.orders() == (btc_order, eth_order)
    assert state.orders_for(btc_iid) == (btc_order,)

    state.clear()
    assert state.current is None
    assert state.balances() == ()
