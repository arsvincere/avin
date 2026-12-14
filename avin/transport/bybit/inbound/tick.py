# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

"""Bybit V5 WebSocket & public CSV archive trade (tick) schema.

WS Topic: publicTrade.{symbol} (e.g. "publicTrade.BTCUSDT")
CSV Archive (perp): https://bybit.com/{symbol}/{symbol}{date}.csv.gz
CSV Archive (spot): https://bybit.com/{symbol}/{symbol}_{date}.csv.gz

Raw JSON example (WS):
{
    "topic": "publicTrade.BTCUSDT",      # stream topic
    "type": "snapshot",                  # packet type (always "snapshot")
    "ts": 1672304486868,                 # server push time (ms)
    "data": [
        {
            "T": 1672304486865,          # trade execution time (ms)
            "s": "BTCUSDT",              # symbol name
            "S": "Buy",                  # taker side ("Buy" / "Sell")
            "v": "0.001",                # trade size (base currency)
            "p": "16578.50",             # trade price
            "L": "PlusTick",             # tick direction (futures only)
            "i": "20f43950-...",         # exchange trade id
            "BT": false,                 # block trade flag
            "RPI": false,                # retail price improvement flag
            "seq": 1783284617            # cross sequence number
        }
    ]
}

Raw CSV header (perp):
timestamp,symbol,side,size,price,tickDirection,trdMatchID,grossValue,homeNotional,foreignNotional

Raw CSV header (spot):
id,timestamp,price,volume,side
"""

import csv
import io

import msgspec

from avin.domain.chrono.time import MILLI, SECOND, Time
from avin.domain.data.provider import Provider
from avin.domain.event.asset import TickEvent
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.symbol import Symbol
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.side import Side
from avin.transport.bybit.inbound._mapper import InMapper


class BybitWsTickItem(msgspec.Struct, frozen=True):
    # Время исполнения сделки (Unix timestamp в миллисекундах)
    time: int = msgspec.field(name="T")
    # Тикер инструмента (например, "BTCUSDT")
    symbol: str = msgspec.field(name="s")
    # Направление тейкера ("Buy" или "Sell")
    side: str = msgspec.field(name="S")
    # Объем сделки в базовой валюте
    qty: str = msgspec.field(name="v")
    # Цена сделки
    price: str = msgspec.field(name="p")
    # Уникальный биржевой ID сделки
    trade_id: str = msgspec.field(name="i")
    # Порядковый номер кросс-последовательности движка биржи
    seq: int
    # Флаг внебиржевой блочной сделки (Block Trade)
    block_trade: bool = msgspec.field(name="BT", default=False)
    # Флаг сделки Retail Price Improvement (RPI)
    rpi: bool = msgspec.field(name="RPI", default=False)
    # Направление изменения цены ("PlusTick", "ZeroPlusTick",
    # "MinusTick", "ZeroMinusTick" — приходит только для фьючерсов)
    tick_direction: str | None = msgspec.field(name="L", default=None)

    def to_tick(self) -> Tick:
        price = float(self.price)
        qty = float(self.qty)

        return Tick(
            time=Time(self.time * MILLI),
            side=Side.BUY if self.side == "Buy" else Side.SELL,
            price=price,
            qty=qty,
            amount=price * qty,
        )


class BybitWsTickMsg(msgspec.Struct, frozen=True):
    # Имя топика (например, "publicTrade.BTCUSDT")
    topic: str
    # Тип пакета данных (всегда "snapshot")
    type: str
    # Время генерации пакета системой биржи (Unix timestamp, мс)
    ts: int
    # Список обезличенных сделок в хронологическом порядке
    data: list[BybitWsTickItem]

    def to_tick_events(self, raw_category: str) -> list[TickEvent]:
        parts = self.topic.split(".")
        if len(parts) != 2 or parts[0] != "publicTrade":
            raise ValueError(f"Unexpected Bybit trade topic: {self.topic}")

        symbol = Symbol(
            Exchange.BYBIT,
            InMapper.category(raw_category),
            Ticker(parts[1]),
        )
        iid = InstrumentId(Provider.BYBIT, symbol)

        return [
            TickEvent(
                iid=iid,
                tick=item.to_tick(),
            )
            for item in self.data
        ]


class BybitHttpTickCsv:
    @staticmethod
    def from_perp_csv(raw_csv: str) -> list[Tick]:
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
            side = Side.BUY if row[2] == "Buy" else Side.SELL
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
    def from_spot_csv(raw_csv: str) -> list[Tick]:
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
            side = Side.BUY if row[4] == "Buy" else Side.SELL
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
