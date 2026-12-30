# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart
from avin.domain.chrono.time import Time
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.instrument_id import Symbol
from avin.domain.market.side import Side

from tests._factories.instrument import make_symbol
from tests._factories.time import make_time


def make_bar(
    time: str | Time = "2026-01-01 00:00:00",
    *,
    o: float = 100.0,
    h: float | None = None,
    l: float | None = None,  # noqa: E741
    c: float = 105.0,
    v: float = 10.0,
) -> Bar:
    t = make_time(time)
    high = h if h is not None else max(o, c) + 5.0
    low = l if l is not None else min(o, c) - 5.0

    return Bar(time=t, open=o, high=high, low=low, close=c, volume=v)


def make_bars(
    count: int = 5,
    *,
    start: str | Time = "2026-01-01 00:00:00",
    tf: TimeFrame = TimeFrame.H1,
    base_price: float = 100.0,
    step: float = 1.0,
) -> list[Bar]:
    t = make_time(start)
    result: list[Bar] = []

    for i in range(count):
        open_p = base_price + i * step
        close_p = open_p + step
        result.append(
            Bar(
                time=t,
                open=open_p,
                high=max(open_p, close_p) + 2.0,
                low=min(open_p, close_p) - 2.0,
                close=close_p,
                volume=10.0 + i,
            )
        )
        t = tf.end_frame(t)

    return result


def make_tick(
    time: str | Time = "2026-01-01 00:00:00",
    *,
    side: Side = Side.BUY,
    price: float = 100.0,
    qty: float = 1.5,
    amount: float | None = None,
) -> Tick:
    t = make_time(time)
    amt = amount if amount is not None else price * qty

    return Tick(time=t, side=side, price=price, qty=qty, amount=amt)


def make_chart(
    bars: list[Bar] | None = None,
    *,
    symbol: str | Symbol = "BYBIT.PERPETUAL.BTCUSDT",
    tf: TimeFrame = TimeFrame.H1,
) -> Chart:
    resolved_symbol = (
        symbol if isinstance(symbol, Symbol) else make_symbol(symbol)
    )
    return Chart(symbol=resolved_symbol, tf=tf, bars=bars)
