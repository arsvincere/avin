# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

"""Bybit V5 WebSocket & REST execution (fill) schema.

WS Topic: execution
REST Endpoint: GET /v5/execution/list

Raw JSON example (WS):
{
    "id": "592324803b2785-...",          # message id
    "topic": "execution",                # stream topic
    "creationTime": 1672364174455,       # packet creation time (ms)
    "data": [
        {
            "category": "linear",        # product type ("spot" / "linear")
            "symbol": "BTCUSDT",         # symbol name
            "execFee": "0.005061",       # execution fee (negative = rebate)
            "execId": "7e2ae69c-...",    # trade id
            "execPrice": "16870",        # execution price
            "execQty": "0.001",          # executed size
            "execType": "Trade",         # "Trade", "Funding", "AdlTrade"...
            "execValue": "16.87",        # executed value
            "isMaker": false,            # true = maker, false = taker
            "feeRate": "0.0003",         # trading fee rate
            "orderId": "c6f055d9-...",   # ext id
            "orderLinkId": "0195...",    # AVIN order id (empty if manual)
            "orderPrice": "16870",       # order limit price
            "orderQty": "0.001",         # total order size
            "orderType": "Limit",        # "Market" / "Limit"
            "side": "Buy",               # "Buy" / "Sell"
            "execTime": "1672364174443", # execution time (ms as string)
            "seq": 8837863975            # cross sequence number
        }
    ]
}
"""

import logging

import msgspec

from avin.core.id import Id
from avin.domain.account.venue import Venue
from avin.domain.event.port import FillEvent
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.symbol import Symbol
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.amount import Amount
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.fill import Fill
from avin.transport.bybit.inbound._mapper import InMapper

log = logging.getLogger(__name__)


class BybitFillItem(msgspec.Struct, frozen=True):
    # Тикер инструмента (например, "BTCUSDT")
    symbol: str
    # Биржевой ID родительского ордера
    order_id: str = msgspec.field(name="orderId")
    # Клиентский ID ордера из AVIN (пустая строка, если ордер создан вручную)
    order_link_id: str = msgspec.field(name="orderLinkId")
    # Уникальный биржевой ID исполнения (сделки)
    exec_id: str = msgspec.field(name="execId")
    # Тип исполнения ("Trade", "Funding", "AdlTrade", "BustTrade", "Settle")
    exec_type: str = msgspec.field(name="execType")
    # Направление сделки ("Buy" или "Sell")
    side: str
    # Фактическая цена исполнения
    exec_price: str = msgspec.field(name="execPrice")
    # Исполненный объем в базовой валюте
    exec_qty: str = msgspec.field(name="execQty")
    # Комиссия за исполнение (отрицательная при рибейте мейкера)
    exec_fee: str = msgspec.field(name="execFee")
    # Время исполнения сделки (Unix timestamp в мс в виде строки)
    exec_time: str = msgspec.field(name="execTime")
    # Флаг мейкера: True — мейкер, False — тейкер
    is_maker: bool = msgspec.field(name="isMaker", default=False)
    # Порядковый номер кросс-последовательности движка биржи
    seq: int = 0

    # Категория инструмента ("spot", "linear", "inverse", "option")
    # приходит в WS внутри элемента, в REST — на уровень выше, поэтому дефолт
    category: str = ""

    def to_fill(
        self,
        account_id: Id,
        raw_category: str | None = None,
    ) -> Fill:
        cat = raw_category if raw_category is not None else self.category
        symbol = Symbol(
            Exchange.BYBIT,
            InMapper.category(cat),
            Ticker(self.symbol),
        )

        return Fill(
            venue=Venue.BYBIT,
            account_id=account_id,
            order_id=Id.from_str(self.order_link_id),
            id=Id.new(),
            symbol=symbol,
            time=InMapper.time(self.exec_time),
            side=Side.BUY if self.side == "Buy" else Side.SELL,
            price=Price.from_str(self.exec_price),
            qty=Quantity.from_str(self.exec_qty),
            commission=Amount.from_str(self.exec_fee),
            ext_id=self.exec_id,
        )


class BybitWsFillMsg(msgspec.Struct, frozen=True):
    # Уникальный ID сообщения WebSocket
    id: str
    # Имя топика (всегда "execution")
    topic: str
    # Время генерации пакета системой биржи (Unix timestamp, мс)
    creation_time: int = msgspec.field(name="creationTime")
    # Список исполнений (сделок, начислений фандинга и т.д.)
    data: list[BybitFillItem]

    def to_fill_events(self, account_id: Id) -> list[FillEvent]:
        fills = _to_fills(account_id, self.data)
        return [FillEvent(f) for f in fills]


class BybitHttpFillResponse(msgspec.Struct, frozen=True):
    # Категория инструмента ("spot", "linear", "inverse", "option")
    category: str
    # Список исполнений на текущей странице
    items: list[BybitFillItem] = msgspec.field(name="list")
    # Курсор для пагинации следующей страницы (пустая строка если страниц нет)
    next_page_cursor: str = msgspec.field(name="nextPageCursor", default="")

    def to_fills(self, account_id: Id) -> list[Fill]:
        return _to_fills(account_id, self.items, raw_category=self.category)


def _to_fills(
    account_id: Id,
    items: list[BybitFillItem],
    raw_category: str | None = None,
) -> list[Fill]:
    fills: list[Fill] = []
    for item in items:
        if not item.order_link_id:
            log.warning(f"Unlinked fill: {item}")
            continue
        if item.exec_type != "Trade":
            continue

        fills.append(item.to_fill(account_id, raw_category=raw_category))

    return fills
