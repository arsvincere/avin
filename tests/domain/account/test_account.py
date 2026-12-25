# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec
import pytest
from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.market.amount import Amount
from avin.domain.market.currency import Currency
from avin.domain.market.money import Money
from tests._factories.account import make_account, make_position
from tests._factories.instrument import make_symbol
from tests._factories.order import make_market_order


def test_account_new() -> None:
    acc = Account.new(name="Main", ext_id="acc_1")
    assert acc.name == "Main"
    assert acc.ext_id == "acc_1"
    assert acc.balances == {}
    assert acc.positions == {}
    assert acc.orders == {}
    assert acc.id is not None


def test_account_invariants_empty_strings() -> None:
    with pytest.raises(ValueError, match="name cannot be empty"):
        Account.new(name="   ", ext_id="acc_1")

    with pytest.raises(ValueError, match="external id cannot be empty"):
        Account.new(name="Main", ext_id="")


def test_account_invariants_mismatched_keys() -> None:
    btc_symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    eth_symbol = make_symbol("BYBIT.PERPETUAL.ETHUSDT")

    usdt_money = Money(Amount(100.0), Currency.USDT)
    with pytest.raises(ValueError, match="Balance key"):
        Account(
            name="Main",
            balances={Currency.RUB: usdt_money},
            positions={},
            orders={},
            id=Id.new(),
            ext_id="acc_1",
        )

    btc_pos = make_position(btc_symbol)
    with pytest.raises(ValueError, match="Position key"):
        Account(
            name="Main",
            balances={},
            positions={eth_symbol: btc_pos},
            orders={},
            id=Id.new(),
            ext_id="acc_1",
        )

    order = make_market_order(btc_symbol)
    with pytest.raises(ValueError, match="Order key"):
        Account(
            name="Main",
            balances={},
            positions={},
            orders={Id.new(): order},
            id=Id.new(),
            ext_id="acc_1",
        )


def test_account_balances() -> None:
    acc = make_account()
    assert acc.balance(Currency.USDT) == Money(Amount(0.0), Currency.USDT)

    usdt = Money(Amount(1500.0), Currency.USDT)
    acc.set_balance(usdt)
    assert acc.balance(Currency.USDT) == usdt
    assert acc.balance(Currency.RUB) == Money(Amount(0.0), Currency.RUB)


def test_account_positions() -> None:
    btc_symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    acc = make_account()
    assert acc.position(btc_symbol) is None

    pos = make_position(btc_symbol, qty=2.0, avg_price=60000.0)
    acc.set_position(pos)
    assert acc.position(btc_symbol) == pos

    acc.remove_position(btc_symbol)
    assert acc.position(btc_symbol) is None
    acc.remove_position(btc_symbol)


def test_account_orders() -> None:
    btc_symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    acc = make_account()
    order = make_market_order(btc_symbol)
    assert acc.order(order.id) is None

    acc.set_order(order)
    assert acc.order(order.id) == order

    acc.remove_order(order.id)
    assert acc.order(order.id) is None
    acc.remove_order(order.id)


def test_account_msgspec_roundtrip() -> None:
    btc_symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    acc = make_account(usdt=5000.0)
    acc.set_position(make_position(btc_symbol))
    acc.set_order(make_market_order(btc_symbol))

    encoded = msgspec.msgpack.encode(acc)
    decoded = msgspec.msgpack.decode(encoded, type=Account)
    assert decoded == acc
