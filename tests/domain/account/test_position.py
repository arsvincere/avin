# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.account.position import Position
from avin.domain.market.amount import Amount
from avin.domain.market.direction import Direction
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from tests._factories.account import make_position
from tests._factories.instrument import make_symbol
from tests._factories.order import make_fill


def test_position_init_and_invariants() -> None:
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    pos = make_position(symbol, qty=2.0, avg_price=50000.0)
    assert pos.amount == Amount(100000.0)

    with pytest.raises(ValueError, match="must be positive"):
        Position(
            symbol=symbol,
            dir=Direction.LONG,
            qty=Quantity(0.0),
            avg_price=Price(50000.0),
        )


def test_position_from_fill() -> None:
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    buy_fill = make_fill(side=Side.BUY, price=50000.0, qty=1.5)
    long_pos = Position.from_fill(symbol, buy_fill)
    assert long_pos.symbol == symbol
    assert long_pos.dir is Direction.LONG
    assert long_pos.qty == Quantity(1.5)
    assert long_pos.avg_price == Price(50000.0)

    sell_fill = make_fill(side=Side.SELL, price=60000.0, qty=2.0)
    short_pos = Position.from_fill(symbol, sell_fill)
    assert short_pos.dir is Direction.SHORT
    assert short_pos.qty == Quantity(2.0)
    assert short_pos.avg_price == Price(60000.0)


def test_position_pnl() -> None:
    long_pos = make_position(dir=Direction.LONG, qty=2.0, avg_price=50000.0)
    assert long_pos.unrealized_pnl(Price(55000.0)) == Amount(10000.0)
    assert long_pos.pnl_percent(Price(55000.0)) == 10.0

    short_pos = make_position(dir=Direction.SHORT, qty=2.0, avg_price=50000.0)
    assert short_pos.unrealized_pnl(Price(45000.0)) == Amount(10000.0)
    assert short_pos.pnl_percent(Price(45000.0)) == 10.0

    zero_price_pos = make_position(dir=Direction.LONG, qty=1.0, avg_price=0.0)
    assert zero_price_pos.pnl_percent(Price(100.0)) == 0.0


def test_position_apply_fill_increase() -> None:
    pos = make_position(dir=Direction.LONG, qty=1.0, avg_price=50000.0)
    fill = make_fill(side=Side.BUY, price=60000.0, qty=1.0)
    updated = pos.apply_fill(fill)
    assert updated is not None
    assert updated.dir is Direction.LONG
    assert updated.qty == Quantity(2.0)
    assert updated.avg_price == Price(55000.0)


def test_position_apply_fill_partial_close() -> None:
    pos = make_position(dir=Direction.LONG, qty=3.0, avg_price=50000.0)
    fill = make_fill(side=Side.SELL, price=60000.0, qty=1.0)
    updated = pos.apply_fill(fill)
    assert updated is not None
    assert updated.dir is Direction.LONG
    assert updated.qty == Quantity(2.0)
    assert updated.avg_price == Price(50000.0)


def test_position_apply_fill_full_close() -> None:
    pos = make_position(dir=Direction.SHORT, qty=2.0, avg_price=50000.0)
    fill = make_fill(side=Side.BUY, price=48000.0, qty=2.0)
    assert pos.apply_fill(fill) is None


def test_position_apply_fill_flip() -> None:
    pos = make_position(dir=Direction.LONG, qty=1.0, avg_price=50000.0)
    fill = make_fill(side=Side.SELL, price=52000.0, qty=2.5)
    flipped = pos.apply_fill(fill)
    assert flipped is not None
    assert flipped.dir is Direction.SHORT
    assert flipped.qty == Quantity(1.5)
    assert flipped.avg_price == Price(52000.0)
