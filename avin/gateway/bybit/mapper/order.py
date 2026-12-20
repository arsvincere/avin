# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging
from collections import defaultdict
from typing import Any

import msgspec

from avin.core.id import Id
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.amount import Amount
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.market.venue import Venue
from avin.domain.order.fill import Fill
from avin.domain.order.limit import LimitOrder
from avin.domain.order.market import MarketOrder
from avin.domain.order.order import AnyOrder
from avin.domain.order.order_status import OrderStatus
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.domain.order.time_in_force import TimeInForce
from avin.gateway.bybit.mapper.instrument import InstrumentMapper
from avin.gateway.bybit.mapper.market import MarketMapper
from avin.gateway.bybit.mapper.schema import (
    FillItem,
    FillMsg,
    OrderItem,
    OrderMsg,
)
from avin.gateway.bybit.mapper.time import TimeMapper

log = logging.getLogger(__name__)


class OrderMapper:
    @staticmethod
    def to_bybit_post_payload(order: AnyOrder) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "category": InstrumentMapper.to_bybit_category(
                order.iid.category
            ),
            "symbol": order.iid.ticker.value,
            "side": MarketMapper.to_bybit_side(order.side),
            "qty": str(order.qty),
            "orderLinkId": str(order.id),
        }

        if order.reduce_only:
            payload["reduceOnly"] = True

        match order:
            case MarketOrder():
                payload["orderType"] = "Market"

            case LimitOrder():
                payload["orderType"] = "Limit"
                payload["price"] = str(order.price)
                payload["timeInForce"] = _TO_BYBIT_TIF[order.tif]

            case StopOrder():
                payload["orderType"] = "Market"
                payload["triggerPrice"] = str(order.stop_price)
                payload["triggerBy"] = "LastPrice"
                payload["triggerDirection"] = _TO_BYBIT_DIRECTION[order.side]

            case StopLimitOrder():
                payload["orderType"] = "Limit"
                payload["price"] = str(order.exec_price)
                payload["triggerPrice"] = str(order.stop_price)
                payload["triggerBy"] = "LastPrice"
                payload["timeInForce"] = _TO_BYBIT_TIF[order.tif]
                payload["triggerDirection"] = _TO_BYBIT_DIRECTION[order.side]

        return payload

    @staticmethod
    def to_bybit_amend_payload(order: AnyOrder) -> dict[str, Any]:
        if order.ext_id is None:
            raise ValueError(
                f"Cannot amend order {order.id} without external id"
            )

        payload: dict[str, Any] = {
            "category": InstrumentMapper.to_bybit_category(
                order.iid.category
            ),
            "symbol": order.iid.ticker.value,
            "orderId": order.ext_id,
            "qty": str(order.qty),
        }

        match order:
            case LimitOrder():
                payload["price"] = str(order.price)

            case StopOrder():
                payload["triggerPrice"] = str(order.stop_price)

            case StopLimitOrder():
                payload["triggerPrice"] = str(order.stop_price)
                payload["price"] = str(order.exec_price)

            case MarketOrder():
                raise ValueError("MarketOrder cannot be amended")

        return payload

    @staticmethod
    def to_bybit_cancel_payload(order: AnyOrder) -> dict[str, Any]:
        if order.ext_id is None:
            raise ValueError(
                f"Cannot cancel order {order.id} without external id"
            )

        return {
            "category": InstrumentMapper.to_bybit_category(
                order.iid.category
            ),
            "symbol": str(order.iid.ticker),
            "orderId": order.ext_id,
        }

    @staticmethod
    def from_bybit_ws_fills(
        account_id: Id, raw_msg: dict[str, Any]
    ) -> list[Fill]:
        msg = msgspec.convert(raw_msg, type=FillMsg)
        fills: list[Fill] = []

        for item in msg.data:
            # ордер выставлен не из AVIN а в браузере... игнорим в AVIN
            if not item.orderLinkId:
                log.warning(f"Unlinked fill msg: {item}")
                continue

            # сделки execType == "Trade",
            # начисление фандинга execType == "Funding",
            # автоделеверидж execType == "AdlTrade"...
            if item.execType != "Trade":
                continue

            fills.append(_from_bybit_fill(account_id, item))

        return fills

    @staticmethod
    def from_bybit_ws_orders(
        account_id: Id, raw_msg: dict[str, Any]
    ) -> list[AnyOrder]:
        msg = msgspec.convert(raw_msg, type=OrderMsg)
        orders: list[AnyOrder] = []

        for item in msg.data:
            # ордер выставлен не из AVIN а в браузере...
            if not item.orderLinkId:
                log.warning(f"Unlinked order msg: {item}")
                continue

            # В Bybit V5 WS-топик order не содержит списка отдельных сделок
            # там приходят только агрегированные поля самого ордера
            # (cumExecQty, avgPrice, cumExecFee, leavesQty). Все отдельные
            # сделки с ценой, объёмом, комиссией и execId приходят только в
            # топике execution.
            # Создать валидный ордер со статусом PARTIAL и fills=() нельзя.
            # --
            # Но адаптер сам создаст эвент частичного исполнения по FillEvent
            # в вебсокете
            if item.orderStatus == "PartiallyFilled":
                continue
            # аналогично... На практике из сокета бабита достаются нормально
            # только Posted / Canceled / Rejected / Triggered... остальное
            # собирает движок по филам, а в случае рассинхрона вызывается
            # хттп запрос филов и ордеров и из них клеятся полные AnyOrder
            if item.orderStatus == "Filled":
                continue

            order = _from_bybit_order(account_id, item)
            orders.append(order)

        return orders

    @staticmethod
    def from_bybit_http_fills(
        account_id: Id,
        raw_category: str,
        raw_fills: list[dict[str, Any]],
    ) -> list[Fill]:
        items = msgspec.convert(raw_fills, type=list[FillItem])
        fills: list[Fill] = []

        for item in items:
            # ордер выставлен не из AVIN а в браузере... игнорим в AVIN
            if not item.orderLinkId:
                log.warning(f"Unlinked fill msg: {item}")
                continue

            # сделки execType == "Trade",
            # начисление фандинга execType == "Funding",
            # автоделеверидж execType == "AdlTrade"...
            if item.execType != "Trade":
                continue

            # в http ответе бабит не пишет каторию, прокидываем ее сверху
            enriched = msgspec.structs.replace(item, category=raw_category)
            fills.append(_from_bybit_fill(account_id, enriched))

        return fills

    @staticmethod
    def from_bybit_http_orders(
        account_id: Id,
        raw_category: str,
        raw_orders: list[dict[str, Any]],
        raw_fills: list[dict[str, Any]],
    ) -> list[AnyOrder]:
        fills = OrderMapper.from_bybit_http_fills(
            account_id, raw_category, raw_fills
        )
        fills_by_order: dict[Id, list[Fill]] = defaultdict(list)
        for fill in fills:
            fills_by_order[fill.order_id].append(fill)

        items = msgspec.convert(raw_orders, type=list[OrderItem])
        orders: list[AnyOrder] = []

        for item in items:
            # ордер выставлен не из AVIN а в браузере...
            if not item.orderLinkId:
                log.warning(f"Unlinked order msg: {item}")
                continue

            enriched = msgspec.structs.replace(item, category=raw_category)
            order_id = Id.from_str(item.orderLinkId)
            order_fills = sorted(
                fills_by_order.get(order_id, []), key=lambda f: f.time
            )
            order = _assemble_http_order(account_id, enriched, order_fills)
            orders.append(order)

        return orders


def _from_bybit_fill(account_id: Id, item: FillItem) -> Fill:
    exchange = Exchange.BYBIT
    category = InstrumentMapper.from_bybit_category(item.category)
    ticker = Ticker(item.symbol)

    return Fill(
        venue=Venue.BYBIT,
        account_id=account_id,
        order_id=Id.from_str(item.orderLinkId),
        id=Id.new(),
        iid=InstrumentId(exchange, category, ticker),
        time=TimeMapper.from_bybit_time(item.execTime),
        side=MarketMapper.from_bybit_side(item.side),
        price=Price.from_str(item.execPrice),
        qty=Quantity.from_str(item.execQty),
        commission=Amount.from_str(item.execFee),
        ext_id=item.execId,
    )


def _from_bybit_order(account_id: Id, item: OrderItem) -> AnyOrder:
    exchange = Exchange.BYBIT
    category = InstrumentMapper.from_bybit_category(item.category)
    ticker = Ticker(item.symbol)

    is_stop = bool(item.stopOrderType)
    if is_stop:
        if item.orderType == "Market":
            return StopOrder(
                venue=Venue.BYBIT,
                account_id=account_id,
                id=Id.from_str(item.orderLinkId),
                iid=InstrumentId(exchange, category, ticker),
                side=MarketMapper.from_bybit_side(item.side),
                qty=Quantity.from_str(item.qty),
                stop_price=Price.from_str(item.triggerPrice),
                reduce_only=item.reduceOnly,
                fills=(),
                status=_FROM_BYBIT_STATUS[item.orderStatus],
                ext_id=item.orderId,
            )
        if item.orderType == "Limit":
            return StopLimitOrder(
                venue=Venue.BYBIT,
                account_id=account_id,
                id=Id.from_str(item.orderLinkId),
                iid=InstrumentId(exchange, category, ticker),
                side=MarketMapper.from_bybit_side(item.side),
                qty=Quantity.from_str(item.qty),
                stop_price=Price.from_str(item.triggerPrice),
                exec_price=Price.from_str(item.price),
                reduce_only=item.reduceOnly,
                tif=_FROM_BYBIT_TIF[item.timeInForce],
                fills=(),
                status=_FROM_BYBIT_STATUS[item.orderStatus],
                ext_id=item.orderId,
            )
        raise ValueError(
            f"Unknown Bybit orderType: {item.orderType} (is_stop={is_stop})"
        )

    if item.orderType == "Market":
        return MarketOrder(
            venue=Venue.BYBIT,
            account_id=account_id,
            id=Id.from_str(item.orderLinkId),
            iid=InstrumentId(exchange, category, ticker),
            side=MarketMapper.from_bybit_side(item.side),
            qty=Quantity.from_str(item.qty),
            reduce_only=item.reduceOnly,
            fills=(),
            status=_FROM_BYBIT_STATUS[item.orderStatus],
            ext_id=item.orderId,
        )

    if item.orderType == "Limit":
        return LimitOrder(
            venue=Venue.BYBIT,
            account_id=account_id,
            id=Id.from_str(item.orderLinkId),
            iid=InstrumentId(exchange, category, ticker),
            side=MarketMapper.from_bybit_side(item.side),
            qty=Quantity.from_str(item.qty),
            price=Price.from_str(item.price),
            reduce_only=item.reduceOnly,
            tif=_FROM_BYBIT_TIF[item.timeInForce],
            fills=(),
            status=_FROM_BYBIT_STATUS[item.orderStatus],
            ext_id=item.orderId,
        )

    raise ValueError(
        f"Unknown Bybit orderType: {item.orderType} (is_stop={is_stop})"
    )


def _assemble_http_order(
    account_id: Id,
    item: OrderItem,
    fills: list[Fill],
) -> AnyOrder:
    end_status = _FROM_BYBIT_STATUS[item.orderStatus]
    begin_status = (
        OrderStatus.REJECTED
        if end_status is OrderStatus.REJECTED
        else OrderStatus.POSTED
    )
    begin_item = msgspec.structs.replace(
        item,
        orderStatus="Rejected"
        if begin_status is OrderStatus.REJECTED
        else "New",
    )
    order = _from_bybit_order(account_id, begin_item)

    for fill in fills:
        if order.is_open:
            order = order.apply_fill(fill)

    if end_status is OrderStatus.CANCELED and order.is_open:
        order = order.cancel()

    return order


_FROM_BYBIT_STATUS: dict[str, OrderStatus] = {
    "New": OrderStatus.POSTED,
    "Untriggered": OrderStatus.POSTED,
    "Triggered": OrderStatus.TRIGGERED,
    "PartiallyFilled": OrderStatus.PARTIAL,
    "Filled": OrderStatus.FILLED,
    "Cancelled": OrderStatus.CANCELED,
    # Если условный ордер отменён до триггера, Bybit присылает Deactivated
    "Deactivated": OrderStatus.CANCELED,
    "Rejected": OrderStatus.REJECTED,
}

_FROM_BYBIT_TIF: dict[str, TimeInForce] = {
    "GTC": TimeInForce.GTC,
    "IOC": TimeInForce.IOC,
    "FOK": TimeInForce.FOK,
    "PostOnly": TimeInForce.POST_ONLY,
}

_TO_BYBIT_TIF: dict[TimeInForce, str] = {
    TimeInForce.GTC: "GTC",
    TimeInForce.IOC: "IOC",
    TimeInForce.FOK: "FOK",
    TimeInForce.POST_ONLY: "PostOnly",
}

_TO_BYBIT_DIRECTION: dict[Side, int] = {
    Side.BUY: 1,  # срабатывает при росте до triggerPrice (стоп-покупка)
    Side.SELL: 2,  # срабатывает при падении до triggerPrice (стоп-продажа)
}
