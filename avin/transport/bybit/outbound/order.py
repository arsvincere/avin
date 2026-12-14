# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Any

from avin.domain.order.limit import LimitOrder
from avin.domain.order.market import MarketOrder
from avin.domain.order.order import AnyOrder
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.transport.bybit.outbound._mapper import OutMapper


class BybitOrderRequest:
    @staticmethod
    def post_request(order: AnyOrder) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "category": OutMapper.category(order.symbol.category),
            "symbol": order.symbol.ticker.value,
            "side": OutMapper.side(order.side),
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
                payload["timeInForce"] = OutMapper.tif(order.tif)

            case StopOrder():
                payload["orderType"] = "Market"
                payload["triggerPrice"] = str(order.stop_price)
                payload["triggerBy"] = "LastPrice"
                payload["triggerDirection"] = OutMapper.direction(order.side)

            case StopLimitOrder():
                payload["orderType"] = "Limit"
                payload["price"] = str(order.exec_price)
                payload["triggerPrice"] = str(order.stop_price)
                payload["triggerBy"] = "LastPrice"
                payload["timeInForce"] = OutMapper.tif(order.tif)
                payload["triggerDirection"] = OutMapper.direction(order.side)

        return payload

    @staticmethod
    def amend_request(order: AnyOrder) -> dict[str, Any]:
        if order.ext_id is None:
            raise ValueError(
                f"Cannot amend order {order.id} without external id"
            )

        payload: dict[str, Any] = {
            "category": OutMapper.category(order.symbol.category),
            "symbol": order.symbol.ticker.value,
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
    def cancel_request(order: AnyOrder) -> dict[str, Any]:
        if order.ext_id is None:
            raise ValueError(
                f"Cannot cancel order {order.id} without external id"
            )

        return {
            "category": OutMapper.category(order.symbol.category),
            "symbol": order.symbol.ticker.value,
            "orderId": order.ext_id,
        }
