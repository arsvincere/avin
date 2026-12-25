# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec
import pytest
from avin.core.id import Id
from avin.domain.market.amount import Amount
from avin.domain.market.direction import Direction
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.fill import Fill
from avin.domain.time.time import SECOND, Time
from avin.domain.time.time_range import TimeRange
from avin.domain.trade.trade import Trade, _avg_price
from tests._factories.instrument import make_symbol
from tests._factories.order import make_fill


def _make_timed_fill(
    sec: int,
    side: Side,
    price: float,
    qty: float,
    commission: float = 1.0,
    nsec_offset: int = 0,
) -> Fill:
    ts = Time(1_700_000_000 * SECOND + sec * SECOND + nsec_offset)
    return make_fill(
        time=ts,
        side=side,
        price=price,
        qty=qty,
        commission=commission,
    )


def test_trade_from_fills_long() -> None:
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    f1 = _make_timed_fill(10, Side.BUY, 50000.0, 1.0, commission=2.0)
    f2 = _make_timed_fill(20, Side.SELL, 52000.0, 1.0, commission=3.0)

    trade = Trade.from_fills(
        symbol=symbol,
        strategy="trend",
        dir=Direction.LONG,
        fills=[f2, f1],
        stop_loss=Price(49000.0),
        take_profit=Price(55000.0),
    )

    assert trade.symbol == symbol
    assert trade.strategy == "trend"
    assert trade.dir is Direction.LONG
    assert trade.entry_side is Side.BUY
    assert trade.exit_side is Side.SELL
    assert trade.open_time == f1.time
    assert trade.close_time == f2.time
    assert trade.time_range == TimeRange(f1.time, f2.time)
    assert trade.peak_qty == Quantity(1.0)
    assert trade.traded_qty == Quantity(1.0)
    assert trade.avg_entry_price == Price(50000.0)
    assert trade.avg_exit_price == Price(52000.0)
    assert trade.commission == Amount(5.0)
    assert trade.gross_pnl == Amount(2000.0)
    assert trade.net_pnl == Amount(1995.0)
    assert trade.entry_fills == [f1]
    assert trade.exit_fills == [f2]
    assert trade.stop_loss == Price(49000.0)
    assert trade.take_profit == Price(55000.0)
    assert trade.efficiency == 199.5


def test_trade_from_fills_short_scaling() -> None:
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    f1 = _make_timed_fill(0, Side.SELL, 60000.0, 2.0, commission=1.0)
    f2 = _make_timed_fill(5, Side.BUY, 58000.0, 1.0, commission=1.0)
    f3 = _make_timed_fill(10, Side.SELL, 59000.0, 2.0, commission=1.0)
    f4 = _make_timed_fill(20, Side.BUY, 56500.0, 3.0, commission=1.0)

    trade = Trade.from_fills(
        symbol=symbol,
        strategy="retrace",
        dir=Direction.SHORT,
        fills=[f1, f2, f3, f4],
    )

    assert trade.dir is Direction.SHORT
    assert trade.peak_qty == Quantity(3.0)
    assert trade.traded_qty == Quantity(4.0)
    assert trade.avg_entry_price == Price(59500.0)
    assert trade.avg_exit_price == Price(56875.0)
    assert trade.commission == Amount(4.0)
    assert trade.gross_pnl == Amount(10500.0)
    assert trade.net_pnl == Amount(10496.0)
    assert trade.entry_fills == [f1, f3]
    assert trade.exit_fills == [f2, f4]


def test_trade_efficiency_subsecond() -> None:
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    f1 = _make_timed_fill(
        0, Side.BUY, 100.0, 1.0, commission=0.0, nsec_offset=0
    )
    f2 = _make_timed_fill(
        0, Side.SELL, 110.0, 1.0, commission=0.0, nsec_offset=500_000_000
    )

    trade = Trade.from_fills(
        symbol=symbol,
        strategy="scalp",
        dir=Direction.LONG,
        fills=[f1, f2],
    )
    assert trade.efficiency == 10.0


def test_trade_invariants() -> None:
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    f1 = _make_timed_fill(10, Side.BUY, 100.0, 1.0)
    f2 = _make_timed_fill(20, Side.SELL, 110.0, 1.0)

    with pytest.raises(ValueError, match="at least two fills"):
        Trade(
            symbol=symbol,
            strategy="s",
            dir=Direction.LONG,
            open_time=f1.time,
            close_time=f2.time,
            peak_qty=Quantity(1.0),
            traded_qty=Quantity(1.0),
            avg_entry_price=Price(100.0),
            avg_exit_price=Price(110.0),
            commission=Amount(1.0),
            gross_pnl=Amount(10.0),
            net_pnl=Amount(9.0),
            fills=[f1],
            stop_loss=None,
            take_profit=None,
            id=Id.new(),
        )

    with pytest.raises(ValueError, match="quantities cannot be zero"):
        Trade(
            symbol=symbol,
            strategy="s",
            dir=Direction.LONG,
            open_time=f1.time,
            close_time=f2.time,
            peak_qty=Quantity(0.0),
            traded_qty=Quantity(1.0),
            avg_entry_price=Price(100.0),
            avg_exit_price=Price(110.0),
            commission=Amount(1.0),
            gross_pnl=Amount(10.0),
            net_pnl=Amount(9.0),
            fills=[f1, f2],
            stop_loss=None,
            take_profit=None,
            id=Id.new(),
        )

    with pytest.raises(ValueError, match="Peak quantity cannot exceed"):
        Trade(
            symbol=symbol,
            strategy="s",
            dir=Direction.LONG,
            open_time=f1.time,
            close_time=f2.time,
            peak_qty=Quantity(2.0),
            traded_qty=Quantity(1.0),
            avg_entry_price=Price(100.0),
            avg_exit_price=Price(110.0),
            commission=Amount(1.0),
            gross_pnl=Amount(10.0),
            net_pnl=Amount(9.0),
            fills=[f1, f2],
            stop_loss=None,
            take_profit=None,
            id=Id.new(),
        )

    with pytest.raises(ValueError, match="Open time cannot be greater"):
        Trade(
            symbol=symbol,
            strategy="s",
            dir=Direction.LONG,
            open_time=f2.time,
            close_time=f1.time,
            peak_qty=Quantity(1.0),
            traded_qty=Quantity(1.0),
            avg_entry_price=Price(100.0),
            avg_exit_price=Price(110.0),
            commission=Amount(1.0),
            gross_pnl=Amount(10.0),
            net_pnl=Amount(9.0),
            fills=[f1, f2],
            stop_loss=None,
            take_profit=None,
            id=Id.new(),
        )


def test_trade_from_fills_validation_errors() -> None:
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    f_buy = _make_timed_fill(10, Side.BUY, 100.0, 1.0)
    f_sell_over = _make_timed_fill(20, Side.SELL, 110.0, 2.0)

    with pytest.raises(ValueError, match="cannot become negative"):
        Trade.from_fills(
            symbol=symbol,
            strategy="s",
            dir=Direction.LONG,
            fills=[f_buy, f_sell_over],
        )

    f_buy_2 = _make_timed_fill(20, Side.BUY, 110.0, 1.0)
    with pytest.raises(ValueError, match="not closed"):
        Trade.from_fills(
            symbol=symbol,
            strategy="s",
            dir=Direction.LONG,
            fills=[f_buy, f_buy_2],
        )

    with pytest.raises(ValueError, match="cannot be zero"):
        _avg_price([])


def test_trade_msgspec_roundtrip() -> None:
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    f1 = _make_timed_fill(10, Side.BUY, 100.0, 1.0)
    f2 = _make_timed_fill(20, Side.SELL, 110.0, 1.0)
    trade = Trade.from_fills(
        symbol=symbol,
        strategy="trend",
        dir=Direction.LONG,
        fills=[f1, f2],
    )

    encoded = msgspec.json.encode(trade)
    decoded = msgspec.json.decode(encoded, type=Trade)
    assert decoded == trade
