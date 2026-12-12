# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.side import Side
from avin.domain.time.time import Time
from avin.domain.time.timeframe import TimeFrame

from tests._factories.instrument import make_iid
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

    return Bar(t=t, o=o, h=high, l=low, c=c, v=v)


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
                t=t,
                o=open_p,
                h=max(open_p, close_p) + 2.0,
                l=min(open_p, close_p) - 2.0,
                c=close_p,
                v=10.0 + i,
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
    iid: str | InstrumentId = "BYBIT.PERPETUAL.BTCUSDT",
    tf: TimeFrame = TimeFrame.H1,
) -> Chart:
    resolved_iid = iid if isinstance(iid, InstrumentId) else make_iid(iid)
    return Chart(iid=resolved_iid, tf=tf, bars=bars)
