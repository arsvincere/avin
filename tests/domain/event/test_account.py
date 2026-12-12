# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.event.account import (
    AccountChanged,
    AccountSynced,
    BalancesSynced,
    OrdersSynced,
    PositionsSynced,
)
from avin.domain.market.amount import Amount
from avin.domain.market.currency import Currency
from avin.domain.market.money import Money
from tests._factories.account import make_account, make_position
from tests._factories.order import make_market_order


def test_account_events_creation_and_immutability() -> None:
    acc = make_account()
    money = Money(Amount(1000.0), Currency.USDT)
    order = make_market_order()
    pos = make_position()

    ev_changed = AccountChanged(account=acc)
    ev_synced = AccountSynced(account=acc)
    ev_bal = BalancesSynced(balances=[money])
    ev_ord = OrdersSynced(orders=[order])
    ev_pos = PositionsSynced(positions=[pos])

    assert ev_changed.account is acc
    assert ev_synced.account is acc
    assert ev_bal.balances == [money]
    assert ev_ord.orders == [order]
    assert ev_pos.positions == [pos]

    with pytest.raises(AttributeError):
        ev_changed.account = make_account("Other")  # type: ignore[misc]
