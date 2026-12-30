# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

"""Bybit V5 WebSocket & REST kline (bar) schema.

WS Topic: kline.{interval}.{symbol} (e.g. "kline.5.BTCUSDT")
REST Endpoint: GET /v5/market/kline

Raw JSON example (WS):
{
    "topic": "kline.5.BTCUSDT",          # stream topic
    "data": [
        {
            "start": 1672324800000,      # candle open time (ms)
            "end": 1672325099999,        # candle close time (ms)
            "interval": "5",             # timeframe ("1", "5", "60", "D"...)
            "open": "16649.5",           # open price
            "close": "16677",            # current or final close price
            "high": "16677",             # highest price
            "low": "16608",              # lowest price
            "volume": "2.081",           # base currency volume
            "turnover": "34666.4005",    # quote currency turnover
            "confirm": false,            # true = closed, false = forming
            "timestamp": 1672324988882   # last matched order time (ms)
        }
    ],
    "ts": 1672324988882,                 # server push time (ms)
    "type": "snapshot"                   # packet type (always "snapshot")
}

Raw JSON example (REST):
{
    "category": "linear",                # product type ("spot" / "linear")
    "symbol": "BTCUSDT",                 # symbol name
    "list": [                            # reverse sorted by startTime
        [
            "1670608800000",             # [0] startTime (ms as string)
            "17071",                     # [1] openPrice
            "17073",                     # [2] highPrice
            "17027",                     # [3] lowPrice
            "17055.5",                   # [4] closePrice
            "268611",                    # [5] volume (base currency)
            "15.74462667"                # [6] turnover (quote currency)
        ]
    ]
}
"""

import msgspec

from avin.domain.chart.bar import Bar
from avin.domain.chrono.time import MILLI, Time
from avin.domain.data.provider import Provider
from avin.domain.event.asset import BarEvent
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.symbol import Symbol
from avin.domain.instrument.ticker import Ticker
from avin.transport.bybit.inbound._mapper import InMapper


class BybitWsBarItem(msgspec.Struct, frozen=True):
    # Время открытия свечи (Unix timestamp в миллисекундах)
    start: int
    # Время закрытия свечи (Unix timestamp в миллисекундах)
    end: int
    # Интервал свечи ("1", "3", "5", "15", "30", "60", "120", "240",
    # "360", "720", "D", "W", "M")
    interval: str
    # Цена открытия свечи
    open: str
    # Текущая или итоговая цена закрытия свечи
    close: str
    # Максимальная цена за интервал
    high: str
    # Минимальная цена за интервал
    low: str
    # Объем торгов в базовой валюте (например, в BTC для BTCUSDT)
    volume: str
    # Оборот торгов в валюте котирования (например, в USDT для BTCUSDT)
    turnover: str
    # Флаг закрытия свечи: True — свеча закрыта, False — еще формируется
    confirm: bool
    # Время последнего сматченного ордера в свече (Unix timestamp, мс)
    timestamp: int

    def to_bar(self) -> Bar:
        return Bar(
            time=Time(self.start * MILLI),
            open=float(self.open),
            high=float(self.high),
            low=float(self.low),
            close=float(self.close),
            volume=float(self.volume),
        )


class BybitWsBarMsg(msgspec.Struct, frozen=True):
    # Имя топика (например, "kline.5.BTCUSDT")
    topic: str
    # Тип пакета данных (всегда "snapshot")
    type: str
    # Время генерации пакета системой биржи (Unix timestamp, мс)
    ts: int
    # Список обновлений свечей
    data: list[BybitWsBarItem]

    def to_bar_events(self, raw_category: str) -> list[BarEvent]:
        parts = self.topic.split(".")
        if len(parts) != 3 or parts[0] != "kline":
            raise ValueError(f"Unexpected Bybit kline topic: {self.topic}")

        symbol = Symbol(
            Exchange.BYBIT,
            InMapper.category(raw_category),
            Ticker(parts[2]),
        )
        iid = InstrumentId(Provider.BYBIT, symbol)
        tf = InMapper.timeframe(parts[1])

        return [
            BarEvent(
                iid=iid,
                tf=tf,
                bar=item.to_bar(),
            )
            for item in self.data
        ]


# все поля с дефолтом, потому что при срабатывании рейт лимитера или еще
# или монета не торговалась в запрошенном периоде - бабит пришлет {}
class BybitHttpBarResponse(msgspec.Struct, frozen=True):
    # Категория инструмента ("spot", "linear", "inverse")
    category: str = ""
    # Тикер инструмента (например, "BTCUSDT")
    symbol: str = ""
    # Список свечей в обратном порядке: [start_ms, o, h, l, c, vol, turnover]
    items: list[list[str]] = msgspec.field(
        name="list",
        default_factory=list,
    )

    def to_bars(self) -> list[Bar]:
        return _parse_http_bars(self.items)

    @staticmethod
    def from_list(raw_bars: list[list[str]]) -> list[Bar]:
        return _parse_http_bars(raw_bars)


def _parse_http_bars(raw_bars: list[list[str]]) -> list[Bar]:
    bars = [
        Bar(
            time=Time(int(item[0]) * MILLI),
            open=float(item[1]),
            high=float(item[2]),
            low=float(item[3]),
            close=float(item[4]),
            volume=float(item[5]),
        )
        for item in raw_bars
    ]
    bars.reverse()

    return bars
