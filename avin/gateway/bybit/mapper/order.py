# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import Any

import msgspec

from avin.domain.command.order import AmendOrder, CancelOrder, PostOrder
from avin.domain.event.order import (
    FillEvent,
    OrderCanceled,
    OrderEvent,
    OrderFilled,
    OrderPosted,
    OrderRejected,
)
from avin.domain.id import Id
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.amount import Amount
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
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


class OrderMapper:
    @staticmethod
    def to_bybit_post_payload(cmd: PostOrder) -> dict[str, Any]:
        order = cmd.order
        payload: dict[str, Any] = {
            "category": InstrumentMapper.to_bybit_category(
                order.iid.category
            ),
            "symbol": str(order.iid.ticker),
            "side": MarketMapper.to_bybit_side(order.side),
            "qty": str(order.qty),
            "orderLinkId": str(order.id),
        }

        if order.reduce_only:
            payload["reduceOnly"] = True

        match order:
            case MarketOrder():
                payload["orderType"] = "Market"

            case LimitOrder(price=price, tif=tif):
                payload["orderType"] = "Limit"
                payload["price"] = str(price)
                payload["timeInForce"] = _to_bybit_tif(tif)

            case StopOrder(side=side, stop_price=stop_price):
                payload["orderType"] = "Market"
                payload["triggerPrice"] = str(stop_price)
                payload["triggerDirection"] = _to_bybit_trigger_direction(
                    side
                )

            case StopLimitOrder(
                side=side,
                stop_price=stop_price,
                exec_price=exec_price,
                tif=tif,
            ):
                payload["orderType"] = "Limit"
                payload["price"] = str(exec_price)
                payload["triggerPrice"] = str(stop_price)
                payload["triggerDirection"] = _to_bybit_trigger_direction(
                    side
                )
                payload["timeInForce"] = _to_bybit_tif(tif)

        return payload

    @staticmethod
    def to_bybit_amend_payload(cmd: AmendOrder) -> dict[str, Any]:
        order = cmd.order
        payload: dict[str, Any] = {
            "category": InstrumentMapper.to_bybit_category(
                order.iid.category
            ),
            "symbol": str(order.iid.ticker),
            "orderLinkId": str(order.id),
        }

        if cmd.qty is not None:
            payload["qty"] = str(cmd.qty)

        if cmd.stop_price is not None:
            payload["triggerPrice"] = str(cmd.stop_price)

        if cmd.price is not None:
            payload["price"] = str(cmd.price)
        elif cmd.exec_price is not None:
            payload["price"] = str(cmd.exec_price)

        return payload

    @staticmethod
    def to_bybit_cancel_payload(cmd: CancelOrder) -> dict[str, Any]:
        order = cmd.order

        return {
            "category": InstrumentMapper.to_bybit_category(
                order.iid.category
            ),
            "symbol": str(order.iid.ticker),
            "orderLinkId": str(order.id),
        }

    @staticmethod
    def from_bybit_open_orders(
        category: str,
        raw_orders: list[dict[str, Any]],
    ) -> list[AnyOrder]:
        items = msgspec.convert(raw_orders, type=list[OrderItem])
        cat = InstrumentMapper.from_bybit_category(category)

        return [_to_domain_order(cat, item) for item in items]

    @staticmethod
    def from_bybit_ws_orders(raw_msg: dict[str, Any]) -> list[OrderEvent]:
        msg = msgspec.convert(raw_msg, type=OrderMsg)
        events: list[OrderEvent] = []

        for item in msg.data:
            if not item.orderLinkId or item.orderStatus in (
                "PartiallyFilled",
                "Triggered",
            ):
                continue

            events.append(_to_order_event(item))

        return events

    @staticmethod
    def from_bybit_ws_fills(raw_msg: dict[str, Any]) -> list[FillEvent]:
        msg = msgspec.convert(raw_msg, type=FillMsg)
        events: list[FillEvent] = []

        for item in msg.data:
            if item.execType != "Trade" or not item.orderLinkId:
                continue

            events.append(_to_fill_event(item))

        return events


def _to_bybit_tif(tif: TimeInForce) -> str:
    val = _BYBIT_TIF.get(tif)
    if val is None:
        raise ValueError(f"Unsupported Bybit TimeInForce: {tif}")

    return val


def _from_bybit_tif(tif: str) -> TimeInForce:
    val = _FROM_BYBIT_TIF.get(tif)
    if val is None:
        raise ValueError(f"Unknown Bybit TimeInForce: {tif}")

    return val


def _to_bybit_trigger_direction(side: Side) -> int:
    # 1: срабатывает при росте цены до triggerPrice (стоп-покупка)
    # 2: срабатывает при падении цены до triggerPrice (стоп-продажа)
    return 1 if side is Side.BUY else 2


def _to_fill_event(item: FillItem) -> FillEvent:
    order_id = Id.from_str(item.orderLinkId)
    fill = Fill(
        time=TimeMapper.from_bybit_time(item.execTime),
        side=MarketMapper.from_bybit_side(item.side),
        price=Price(float(item.execPrice)),
        qty=Quantity(float(item.execQty)),
        commission=Amount(float(item.execFee)),
        id=Id.new(),
        order_id=order_id,
        ext_id=item.execId,
    )

    return FillEvent(order_id=order_id, fill=fill)


def _to_order_event(item: OrderItem) -> OrderEvent:
    order_id = Id.from_str(item.orderLinkId)
    status = item.orderStatus

    match status:
        case "New" | "Untriggered":
            qty = Quantity(float(item.qty)) if item.qty else None
            price = (
                Price(float(item.price))
                if item.price and item.orderType == "Limit"
                else None
            )
            stop_price = (
                Price(float(item.triggerPrice))
                if item.triggerPrice and float(item.triggerPrice) > 0
                else None
            )
            return OrderPosted(
                order_id=order_id,
                ext_id=item.orderId,
                qty=qty,
                price=price,
                stop_price=stop_price,
            )
        case "Filled":
            return OrderFilled(order_id=order_id)
        case "Cancelled":
            reason = (
                item.rejectReason
                if item.rejectReason not in _NORMAL_CANCEL_REASONS
                else None
            )
            return OrderCanceled(order_id=order_id, reason=reason)
        case "Deactivated":
            reason = item.rejectReason or "Deactivated by exchange"
            return OrderCanceled(order_id=order_id, reason=reason)
        case "Rejected":
            reason = item.rejectReason or "Rejected by exchange"
            return OrderRejected(order_id=order_id, reason=reason)
        case _:
            raise ValueError(f"Unexpected Bybit orderStatus: {status}")


def _to_domain_order(cat: Category, item: OrderItem) -> AnyOrder:
    order_id = Id.from_str(item.orderLinkId) if item.orderLinkId else Id.new()
    iid = InstrumentId(Exchange.BYBIT, cat, Ticker(item.symbol))
    side = MarketMapper.from_bybit_side(item.side)
    qty = Quantity(float(item.qty))
    status = _from_bybit_order_status(item.orderStatus)
    is_stop = bool(item.triggerPrice and float(item.triggerPrice) > 0)

    match (is_stop, item.orderType):
        case (True, "Market"):
            return StopOrder(
                id=order_id,
                iid=iid,
                side=side,
                qty=qty,
                stop_price=Price(float(item.triggerPrice)),
                reduce_only=item.reduceOnly,
                fills=[],
                ext_id=item.orderId,
                status=status,
            )
        case (True, "Limit"):
            return StopLimitOrder(
                id=order_id,
                iid=iid,
                side=side,
                qty=qty,
                stop_price=Price(float(item.triggerPrice)),
                exec_price=Price(float(item.price)),
                reduce_only=item.reduceOnly,
                tif=_from_bybit_tif(item.timeInForce),
                fills=[],
                ext_id=item.orderId,
                status=status,
            )
        case (False, "Limit"):
            return LimitOrder(
                id=order_id,
                iid=iid,
                side=side,
                qty=qty,
                price=Price(float(item.price)),
                reduce_only=item.reduceOnly,
                tif=_from_bybit_tif(item.timeInForce),
                fills=[],
                ext_id=item.orderId,
                status=status,
            )
        case (False, "Market"):
            return MarketOrder(
                id=order_id,
                iid=iid,
                side=side,
                qty=qty,
                reduce_only=item.reduceOnly,
                fills=[],
                ext_id=item.orderId,
                status=status,
            )
        case _:
            raise ValueError(
                f"Unknown Bybit orderType: {item.orderType} "
                f"(is_stop={is_stop})"
            )


def _from_bybit_order_status(status: str) -> OrderStatus:
    match status:
        case "New" | "Untriggered":
            return OrderStatus.POSTED
        case "PartiallyFilled":
            return OrderStatus.PARTIAL
        case "Filled":
            return OrderStatus.FILLED
        case "Cancelled":
            return OrderStatus.CANCELED
        case "Rejected":
            return OrderStatus.REJECTED
        case _:
            raise ValueError(f"Unknown Bybit orderStatus: {status}")


_BYBIT_TIF: dict[TimeInForce, str] = {
    TimeInForce.GTC: "GTC",
    TimeInForce.IOC: "IOC",
    TimeInForce.FOK: "FOK",
    TimeInForce.POST_ONLY: "PostOnly",
}

_FROM_BYBIT_TIF: dict[str, TimeInForce] = {
    "GTC": TimeInForce.GTC,
    "IOC": TimeInForce.IOC,
    "FOK": TimeInForce.FOK,
    "PostOnly": TimeInForce.POST_ONLY,
}

_NORMAL_CANCEL_REASONS = (
    "",
    "EC_NoError",
    "EC_PerCancelRequest",
    "CancelByUser",
)
