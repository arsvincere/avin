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
from collections.abc import Sequence

import msgspec

from avin.core.id import Id
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.market.venue import Venue
from avin.domain.order.fill import Fill
from avin.domain.order.limit import LimitOrder
from avin.domain.order.market import MarketOrder
from avin.domain.order.order import AnyOrder
from avin.domain.order.order_kind import OrderKind
from avin.domain.order.order_status import OrderStatus
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.domain.order.time_in_force import TimeInForce
from avin.domain.time.time import Time
from avin.gateway.bybit.inbound._mapper import InMapper

log = logging.getLogger(__name__)


class BybitOrderDto(msgspec.Struct, frozen=True):
    id: Id
    venue: Venue
    account_id: Id
    iid: InstrumentId
    kind: OrderKind
    status: OrderStatus
    side: Side
    qty: Quantity
    leaves_qty: Quantity
    filled_qty: Quantity
    price: Price | None
    stop_price: Price | None
    avg_price: Price | None
    tif: TimeInForce
    reduce_only: bool
    ext_id: str
    reject_reason: str | None
    created_time: Time
    updated_time: Time

    def to_order(self, fills: Sequence[Fill] = ()) -> AnyOrder:
        matched_fills = tuple(
            sorted(
                (f for f in fills if f.order_id == self.id),
                key=lambda f: f.time,
            )
        )

        match self.kind:
            case OrderKind.MARKET:
                return MarketOrder(
                    id=self.id,
                    venue=self.venue,
                    account_id=self.account_id,
                    iid=self.iid,
                    side=self.side,
                    qty=self.qty,
                    reduce_only=self.reduce_only,
                    fills=matched_fills,
                    status=self.status,
                    ext_id=self.ext_id,
                )

            case OrderKind.LIMIT:
                assert self.price is not None
                return LimitOrder(
                    id=self.id,
                    venue=self.venue,
                    account_id=self.account_id,
                    iid=self.iid,
                    side=self.side,
                    qty=self.qty,
                    price=self.price,
                    reduce_only=self.reduce_only,
                    tif=self.tif,
                    fills=matched_fills,
                    status=self.status,
                    ext_id=self.ext_id,
                )

            case OrderKind.STOP:
                assert self.stop_price is not None
                return StopOrder(
                    id=self.id,
                    venue=self.venue,
                    account_id=self.account_id,
                    iid=self.iid,
                    side=self.side,
                    qty=self.qty,
                    stop_price=self.stop_price,
                    reduce_only=self.reduce_only,
                    fills=matched_fills,
                    status=self.status,
                    ext_id=self.ext_id,
                )

            case OrderKind.STOP_LIMIT:
                assert self.stop_price is not None
                assert self.price is not None
                return StopLimitOrder(
                    id=self.id,
                    venue=self.venue,
                    account_id=self.account_id,
                    iid=self.iid,
                    side=self.side,
                    qty=self.qty,
                    stop_price=self.stop_price,
                    exec_price=self.price,
                    reduce_only=self.reduce_only,
                    tif=self.tif,
                    fills=matched_fills,
                    status=self.status,
                    ext_id=self.ext_id,
                )


# ── Internal ────────────────────────────────────────────────────────────────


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
    ) -> BybitOrderDto:
        cat = raw_category if raw_category is not None else self.category
        iid = InstrumentId(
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

        return BybitOrderDto(
            id=Id.from_str(self.order_link_id),
            venue=Venue.BYBIT,
            account_id=account_id,
            iid=iid,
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

    def to_dtos(self, account_id: Id) -> list[BybitOrderDto]:
        return _to_dtos(account_id, self.data)


class BybitHttpOrderResponse(msgspec.Struct, frozen=True):
    # Категория инструмента ("spot", "linear", "inverse", "option")
    category: str
    # Список ордеров на текущей странице
    list: list[BybitOrderItem]
    # Курсор для пагинации следующей страницы (пустая строка если страниц нет)
    next_page_cursor: str = msgspec.field(name="nextPageCursor", default="")

    def to_dtos(self, account_id: Id) -> list[BybitOrderDto]:
        return _to_dtos(account_id, self.list, raw_category=self.category)


def _to_dtos(
    account_id: Id,
    items: list[BybitOrderItem],
    raw_category: str | None = None,
) -> list[BybitOrderDto]:
    dtos: list[BybitOrderDto] = []
    for item in items:
        # Пропускаем ордера, выставленные вручную вне AVIN
        if not item.order_link_id:
            log.warning(f"Unlinked order: {item}")
            continue

        dtos.append(item.to_dto(account_id, raw_category=raw_category))

    return dtos
