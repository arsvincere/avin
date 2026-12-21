# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

"""Bybit V5 WebSocket & REST position schema.

WS Topic: position
REST Endpoint: GET /v5/position/list

Raw JSON example (WS):
{
    "id": "5923242c464be9-...",             # message id
    "topic": "position",                    # stream topic
    "creationTime": 1672364262474,          # packet creation time (ms)
    "data": [
        {
            "category": "linear",           # product type ("linear", ...)
            "symbol": "BTCUSDT",            # symbol name
            "side": "Buy",                  # "Buy", "Sell" or "" if closed
            "size": "0.01",                 # position size (always >= 0)
            "positionIdx": 0,               # 0: one-way, 1: buy, 2: sell
            "avgPrice": "16500.0",          # average entry price
            "positionValue": "165.0",       # position value
            "unrealisedPnl": "1.25",        # unrealised PnL
            "curRealisedPnl": "-0.05",      # realised PnL for current leg
            "cumRealisedPnl": "12.40",      # cumulative realised PnL
            "liqPrice": "12000.0",          # liquidation price ("" if none)
            "takeProfit": "0",              # take profit price ("0" if none)
            "stopLoss": "0",                # stop loss price ("0" if none)
            "createdTime": "1672364262444", # creation time (ms as string)
            "updatedTime": "1672364262457", # update time (ms as string)
            "seq": 8837863975               # cross sequence number
        }
    ]
}
"""

import msgspec

from avin.core.id import Id
from avin.domain.account.position import Position
from avin.domain.event.position import (
    PositionClosed,
    PositionEvent,
    PositionUpdated,
)
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.price import Price
from avin.domain.market.venue import Venue
from avin.gateway.bybit.inbound._mapper import InMapper


class BybitPositionItem(msgspec.Struct, frozen=True):
    # Тикер инструмента (например, "BTCUSDT")
    symbol: str
    # Направление позиции ("Buy" — лонг, "Sell" — шорт, "" — закрыта)
    side: str
    # Текущий объем позиции в базовой валюте (всегда >= 0, "0" при закрытии)
    size: str
    # Средняя цена входа в позицию ("0" или "" для закрытой позиции)
    avg_price: str = msgspec.field(name="avgPrice")
    # Индекс позиции (0: one-way mode, 1: hedge buy, 2: hedge sell)
    position_idx: int = msgspec.field(name="positionIdx", default=0)
    # Нереализованный PnL по текущей позиции
    unrealised_pnl: str = msgspec.field(name="unrealisedPnl", default="")
    # Накопленный реализованный PnL по инструменту
    cum_realised_pnl: str = msgspec.field(name="cumRealisedPnl", default="")
    # Расчетная цена ликвидации (пустая строка в Portfolio Margin)
    liq_price: str = msgspec.field(name="liqPrice", default="")
    # Время создания позиции (Unix timestamp в мс в виде строки)
    created_time: str = msgspec.field(name="createdTime", default="")
    # Время последнего обновления позиции (Unix timestamp в мс в виде строки)
    updated_time: str = msgspec.field(name="updatedTime", default="")
    # Порядковый номер кросс-последовательности движка биржи
    seq: int = 0

    # Категория инструмента ("linear", "inverse", "option")
    # приходит в WS внутри элемента, в REST — на уровень выше, поэтому дефолт
    category: str = ""

    def to_position(
        self,
        account_id: Id,
        raw_category: str | None = None,
    ) -> Position | None:
        # Bybit шлет нулевые позиции по старым закрытым позициям
        qty = InMapper.quantity(self.size)
        if qty.is_zero or not self.side:
            return None

        cat = raw_category if raw_category is not None else self.category
        iid = InstrumentId(
            Exchange.BYBIT,
            InMapper.category(cat),
            Ticker(self.symbol),
        )

        return Position(
            venue=Venue.BYBIT,
            account_id=account_id,
            iid=iid,
            dir=InMapper.direction(self.side),
            qty=qty,
            avg_price=Price.from_str(self.avg_price),
        )

    def to_event(
        self,
        account_id: Id,
        raw_category: str | None = None,
    ) -> PositionEvent:
        cat = raw_category if raw_category is not None else self.category
        iid = InstrumentId(
            Exchange.BYBIT,
            InMapper.category(cat),
            Ticker(self.symbol),
        )
        qty = InMapper.quantity(self.size)

        if qty.is_zero or not self.side:
            return PositionClosed(
                venue=Venue.BYBIT,
                account_id=account_id,
                iid=iid,
            )

        pos = Position(
            venue=Venue.BYBIT,
            account_id=account_id,
            iid=iid,
            dir=InMapper.direction(self.side),
            qty=qty,
            avg_price=Price.from_str(self.avg_price),
        )

        return PositionUpdated(position=pos)


class BybitWsPositionMsg(msgspec.Struct, frozen=True):
    # Уникальный ID сообщения WebSocket
    id: str
    # Имя топика (всегда "position")
    topic: str
    # Время генерации пакета системой биржи (Unix timestamp, мс)
    creation_time: int = msgspec.field(name="creationTime")
    # Список обновлений по позициям
    data: list[BybitPositionItem]

    def to_position_events(self, account_id: Id) -> list[PositionEvent]:
        return [item.to_event(account_id) for item in self.data]


class BybitHttpPositionResponse(msgspec.Struct, frozen=True):
    # Категория инструмента ("linear", "inverse", "option")
    category: str
    # Список позиций на текущей странице
    list: list[BybitPositionItem]
    # Курсор для пагинации следующей страницы (пустая строка если страниц нет)
    next_page_cursor: str = msgspec.field(name="nextPageCursor", default="")

    def to_positions(self, account_id: Id) -> list[Position]:
        positions: list[Position] = []
        for item in self.list:
            pos = item.to_position(account_id, raw_category=self.category)
            if pos is not None:
                positions.append(pos)

        return positions
