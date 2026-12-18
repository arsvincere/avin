# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import csv
import io
from typing import Any

import msgspec

from avin.domain.chart.bar import Bar
from avin.domain.command.stream import (
    SubBars,
    SubTicks,
    UnsubBars,
    UnsubTicks,
)
from avin.domain.event.stream import BarEvent, TickEvent
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.side import Side
from avin.domain.market.venue import Venue
from avin.domain.time.time import MILLI, SECOND, Time
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.bybit.mapper.instrument import InstrumentMapper
from avin.gateway.bybit.mapper.schema import (
    BarItem,
    BarMsg,
    TickItem,
    TickMsg,
)
from avin.gateway.bybit.mapper.time import TimeMapper


class MarketMapper:
    @staticmethod
    def from_bybit_side(raw_side: str) -> Side:
        if raw_side == "Buy":
            return Side.BUY

        if raw_side == "Sell":
            return Side.SELL

        raise ValueError(f"Unknown Bybit side: {raw_side}")

    @staticmethod
    def from_bybit_bars(raw_bars: list[list[str]]) -> list[Bar]:
        bars = [_from_bybit_bar(item) for item in raw_bars]
        bars.reverse()

        return bars

    @staticmethod
    def from_bybit_perp_ticks(raw_csv: str) -> list[Tick]:
        # perp CSV: timestamp,symbol,side,size,price,tickDirection,
        # trdMatchID,grossValue,homeNotional,foreignNotional[,RPI]
        reader = csv.reader(io.StringIO(raw_csv))
        header = next(reader, None)
        if header is None:
            raise ValueError("Empty Bybit perpetual ticks CSV")

        if tuple(header[:10]) != _PERP_CSV_HEADER:
            raise ValueError(
                f"Unexpected Bybit perpetual CSV header: {header}"
            )

        ticks: list[Tick] = []
        for row in reader:
            if not row:
                continue

            ts = int(float(row[0]) * SECOND)
            side = MarketMapper.from_bybit_side(row[2])
            qty = float(row[3])
            price = float(row[4])
            amount = float(row[9])

            ticks.append(
                Tick(
                    time=Time(ts),
                    side=side,
                    price=price,
                    qty=qty,
                    amount=amount,
                )
            )

        return ticks

    @staticmethod
    def from_bybit_spot_ticks(raw_csv: str) -> list[Tick]:
        # spot CSV: id,timestamp,price,volume,side[,rpi]
        reader = csv.reader(io.StringIO(raw_csv))
        header = next(reader, None)
        if header is None:
            raise ValueError("Empty Bybit spot ticks CSV")

        if tuple(header[:5]) != _SPOT_CSV_HEADER:
            raise ValueError(f"Unexpected Bybit spot CSV header: {header}")

        ticks: list[Tick] = []
        for row in reader:
            if not row:
                continue

            ts = int(row[1]) * MILLI
            price = float(row[2])
            qty = float(row[3])
            side = MarketMapper.from_bybit_side(row[4])
            amount = price * qty

            ticks.append(
                Tick(
                    time=Time(ts),
                    side=side,
                    price=price,
                    qty=qty,
                    amount=amount,
                )
            )

        return ticks

    @staticmethod
    def from_bybit_ws_bars(
        category: str,
        raw_msg: dict[str, Any],
    ) -> list[BarEvent]:
        msg = msgspec.convert(raw_msg, type=BarMsg)
        parts = msg.topic.split(".")
        if len(parts) != 3 or parts[0] != "kline":
            raise ValueError(f"Unexpected Bybit kline topic: {msg.topic}")

        tf = TimeMapper.from_bybit_tf(parts[1])
        cat = InstrumentMapper.from_bybit_category(category)
        iid = InstrumentId(Exchange.BYBIT, cat, Ticker(parts[2]))

        return [_to_bar_event(iid, tf, item) for item in msg.data]

    @staticmethod
    def from_bybit_ws_ticks(
        category: str,
        raw_msg: dict[str, Any],
    ) -> list[TickEvent]:
        msg = msgspec.convert(raw_msg, type=TickMsg)
        parts = msg.topic.split(".")
        if len(parts) != 2 or parts[0] != "publicTrade":
            raise ValueError(f"Unexpected Bybit trade topic: {msg.topic}")

        cat = InstrumentMapper.from_bybit_category(category)
        iid = InstrumentId(Exchange.BYBIT, cat, Ticker(parts[1]))

        return [_to_tick_event(iid, item) for item in msg.data]

    @staticmethod
    def to_bybit_side(side: Side) -> str:
        return "Buy" if side is Side.BUY else "Sell"

    @staticmethod
    def to_bybit_bar_topic(cmd: SubBars | UnsubBars) -> str:
        interval = TimeMapper.to_bybit_tf(cmd.tf)
        ticker = str(cmd.iid.ticker)

        return f"kline.{interval}.{ticker}"

    @staticmethod
    def to_bybit_tick_topic(cmd: SubTicks | UnsubTicks) -> str:
        ticker = str(cmd.iid.ticker)

        return f"publicTrade.{ticker}"


def _from_bybit_bar(item: list[str]) -> Bar:
    # item = [ts_millisecond, o, h, l, c, vol, val]
    return Bar(
        t=TimeMapper.from_bybit_time(item[0]),
        o=float(item[1]),
        h=float(item[2]),
        l=float(item[3]),
        c=float(item[4]),
        v=float(item[5]),
    )


def _to_bar_event(
    iid: InstrumentId,
    tf: TimeFrame,
    item: BarItem,
) -> BarEvent:
    bar = Bar(
        t=TimeMapper.from_bybit_time(item.start),
        o=float(item.open),
        h=float(item.high),
        l=float(item.low),
        c=float(item.close),
        v=float(item.volume),
    )

    return BarEvent(venue=Venue.BYBIT, iid=iid, tf=tf, bar=bar)


def _to_tick_event(iid: InstrumentId, item: TickItem) -> TickEvent:
    price = float(item.price)
    qty = float(item.qty)
    tick = Tick(
        time=TimeMapper.from_bybit_time(item.time),
        side=MarketMapper.from_bybit_side(item.side),
        price=price,
        qty=qty,
        amount=price * qty,
    )

    return TickEvent(venue=Venue.BYBIT, iid=iid, tick=tick)


_PERP_CSV_HEADER = (
    "timestamp",
    "symbol",
    "side",
    "size",
    "price",
    "tickDirection",
    "trdMatchID",
    "grossValue",
    "homeNotional",
    "foreignNotional",
)

_SPOT_CSV_HEADER = (
    "id",
    "timestamp",
    "price",
    "volume",
    "side",
)
