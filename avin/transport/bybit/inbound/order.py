# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

"""Bybit V5 WebSocket & REST order schema.

WS Topic: order
REST Endpoint: GET /v5/order/realtime & GET /v5/order/history

Raw JSON example (WS):
{
    "id": "5923240c6880ab-...",             # message id
    "topic": "order",                       # stream topic
    "creationTime": 1672364262474,          # packet creation time (ms)
    "data": [
        {
            "category": "linear",           # product type ("spot" / "linear")
            "symbol": "BTCUSDT",            # symbol name
            "orderId": "5cf98598-...",      # exchange order id (ext_id)
            "orderLinkId": "0195...",       # AVIN order id (empty if manual)
            "side": "Buy",                  # "Buy" / "Sell"
            "orderType": "Limit",           # "Market" / "Limit"
            "stopOrderType": "",            # "Stop", "TakeProfit", ""...
            "price": "16500.0",             # limit price ("0" for market)
            "triggerPrice": "0",            # trigger price ("0" if not stop)
            "qty": "0.01",                  # total order size
            "leavesQty": "0.01",            # remaining unexecuted size
            "cumExecQty": "0",              # cumulative executed size
            "avgPrice": "0",                # average filled price ("0" / "")
            "timeInForce": "GTC",           # "GTC" / "IOC" / "FOK" / ..."
            "orderStatus": "New",           # "New", "Filled", "Cancelled"...
            "cancelType": "UNKNOWN",        # cancel reason code
            "rejectReason": "EC_NoError",   # reject reason "EC_NoError" if ok
            "reduceOnly": false,            # reduce-only flag
            "createdTime": "1672364262444", # creation time (ms as string)
            "updatedTime": "1672364262457"  # update time (ms as string)
        }
    ]
}
"""

import logging

import msgspec

from avin.core.id import Id
from avin.domain.account.venue import Venue
from avin.domain.event.dto import OrderDto
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.symbol import Symbol
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.transport.bybit.inbound._mapper import InMapper

log = logging.getLogger(__name__)


class BybitOrderItem(msgspec.Struct, frozen=True):
    # Тикер инструмента (например, "BTCUSDT")
    symbol: str
    # Биржевой ID ордера (ext_id)
    order_id: str = msgspec.field(name="orderId")
    # Клиентский ID ордера из AVIN (пустая строка, если ордер создан вручную)
    order_link_id: str = msgspec.field(name="orderLinkId")
    # Направление заявки ("Buy" или "Sell")
    side: str
    # Базовый тип заявки ("Market" или "Limit")
    order_type: str = msgspec.field(name="orderType")
    # Тип условного триггера ("Stop", "TakeProfit", "StopLoss" или "")
    stop_order_type: str = msgspec.field(name="stopOrderType")
    # Цена лимитного исполнения ("0" или "" для рыночных заявок)
    price: str
    # Цена срабатывания стоп/условного ордера ("0" или "" для обычных)
    trigger_price: str = msgspec.field(name="triggerPrice")
    # Общий объем заявки в базовой валюте
    qty: str
    # Оставшийся неисполненный объем (может приходить "" для закрытых)
    leaves_qty: str = msgspec.field(name="leavesQty")
    # Накопленный исполненный объем
    cum_exec_qty: str = msgspec.field(name="cumExecQty")
    # Средняя цена исполнения ("0" или "" если исполнений не было)
    avg_price: str = msgspec.field(name="avgPrice")
    # Срок действия заявки ("GTC", "IOC", "FOK", "PostOnly")
    time_in_force: str = msgspec.field(name="timeInForce")
    # Текущий статус ("New", "Untriggered", "Triggered", "PartiallyFilled",
    # "Filled", "Cancelled", "Deactivated", "Rejected")
    order_status: str = msgspec.field(name="orderStatus")
    # Тип отмены ("CancelByUser", "CancelByTpSlTsClear", "UNKNOWN"...)
    cancel_type: str = msgspec.field(name="cancelType")
    # Причина отклонения ("EC_NoError" если ошибки нет)
    reject_reason: str = msgspec.field(name="rejectReason")
    # Флаг только сокращения позиции
    reduce_only: bool = msgspec.field(name="reduceOnly")
    # Время создания ордера (Unix timestamp в мс в виде строки)
    created_time: str = msgspec.field(name="createdTime")
    # Время последнего обновления ордера (Unix timestamp в мс в виде строки)
    updated_time: str = msgspec.field(name="updatedTime")

    # Категория инструмента ("spot", "linear", "inverse", "option")
    # приходит в WS внутри элемента, в REST — на уровень выше, поэтому дефолт
    category: str = ""

    def to_dto(
        self,
        account_id: Id,
        raw_category: str | None = None,
    ) -> OrderDto:
        cat = raw_category if raw_category is not None else self.category
        symbol = Symbol(
            Exchange.BYBIT,
            InMapper.category(cat),
            Ticker(self.symbol),
        )
        kind = InMapper.order_kind(
            self.order_type,
            self.stop_order_type,
        )
        status = InMapper.order_status(self.order_status)
        reason = (
            self.reject_reason
            if self.reject_reason and self.reject_reason != "EC_NoError"
            else None
        )

        return OrderDto(
            id=Id.from_str(self.order_link_id),
            venue=Venue.BYBIT,
            account_id=account_id,
            symbol=symbol,
            kind=kind,
            status=status,
            side=Side.BUY if self.side == "Buy" else Side.SELL,
            qty=Quantity.from_str(self.qty),
            leaves_qty=InMapper.quantity(self.leaves_qty),
            filled_qty=InMapper.quantity(self.cum_exec_qty),
            price=InMapper.price(self.price),
            stop_price=InMapper.price(self.trigger_price),
            avg_price=InMapper.price(self.avg_price),
            tif=InMapper.tif(self.time_in_force),
            reduce_only=self.reduce_only,
            ext_id=self.order_id,
            reject_reason=reason,
            created_time=InMapper.time(self.created_time),
            updated_time=InMapper.time(self.updated_time),
        )


class BybitWsOrderMsg(msgspec.Struct, frozen=True):
    # Уникальный ID сообщения WebSocket
    id: str
    # Имя топика (всегда "order")
    topic: str
    # Время генерации пакета системой биржи (Unix timestamp, мс)
    creation_time: int = msgspec.field(name="creationTime")
    # Список обновлений по ордерам
    data: list[BybitOrderItem]

    def to_dtos(self, account_id: Id) -> list[OrderDto]:
        return _to_dtos(account_id, self.data)


class BybitHttpOrderResponse(msgspec.Struct, frozen=True):
    category: str
    # Список ордеров на текущей странице
    items: list[BybitOrderItem] = msgspec.field(name="list")
    # Курсор для пагинации следующей страницы (пустая строка если страниц нет)
    next_page_cursor: str = msgspec.field(name="nextPageCursor", default="")
    # Категория инструмента ("spot", "linear", "inverse", "option")

    def to_dtos(self, account_id: Id) -> list[OrderDto]:
        return _to_dtos(account_id, self.items, raw_category=self.category)


def _to_dtos(
    account_id: Id,
    items: list[BybitOrderItem],
    raw_category: str | None = None,
) -> list[OrderDto]:
    dtos: list[OrderDto] = []
    for item in items:
        # Пропускаем ордера, выставленные вручную вне AVIN
        if not item.order_link_id:
            log.warning(f"Unlinked order: {item}")
            continue

        dtos.append(item.to_dto(account_id, raw_category=raw_category))

    return dtos
