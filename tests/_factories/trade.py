# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.chrono.time import Time
from avin.domain.instrument.instrument_id import Symbol
from avin.domain.market.direction import Direction
from avin.domain.market.price import Price
from avin.domain.trade.trade import Trade

from tests._factories.instrument import make_symbol
from tests._factories.order import make_fill


def make_trade(
    symbol: str | Symbol = "BYBIT.PERPETUAL.BTCUSDT",
    *,
    strategy: str = "test_strategy",
    dir: Direction = Direction.LONG,
    entry_price: float = 100.0,
    exit_price: float = 110.0,
    qty: float = 1.0,
    commission: float = 0.1,
    open_time: str | Time = "2026-01-15 12:00:00",
    close_time: str | Time = "2026-01-15 13:00:00",
    stop_loss: float | None = None,
    take_profit: float | None = None,
) -> Trade:
    resolved_symbol = (
        symbol if isinstance(symbol, Symbol) else make_symbol(symbol)
    )
    f_entry = make_fill(
        time=open_time,
        side=dir.entry_side,
        price=entry_price,
        qty=qty,
        commission=commission / 2,
        ext_id="exec-entry",
    )
    f_exit = make_fill(
        time=close_time,
        side=dir.exit_side,
        price=exit_price,
        qty=qty,
        commission=commission / 2,
        ext_id="exec-exit",
    )
    return Trade.from_fills(
        symbol=resolved_symbol,
        strategy=strategy,
        dir=dir,
        fills=[f_entry, f_exit],
        stop_loss=Price(stop_loss) if stop_loss is not None else None,
        take_profit=Price(take_profit) if take_profit is not None else None,
    )
