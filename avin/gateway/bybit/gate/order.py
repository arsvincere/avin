# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

from avin.domain.event.protocol import EventSink
from avin.domain.event.venue import (
    OrderRejected,
)
from avin.domain.order.order import AnyOrder
from avin.domain.order.order_status import OrderStatus
from avin.gateway.bybit.error import BybitHttpError
from avin.gateway.bybit.outbound.order import BybitOrderRequest
from avin.gateway.bybit.transport.http import BybitHttp
from avin.gateway.registry import GateRegistry

log = logging.getLogger(__name__)


class BybitOrder:
    def __init__(
        self,
        http: BybitHttp,
        registry: GateRegistry,
        sink: EventSink,
    ) -> None:
        self._http = http
        self._registry = registry
        self._sink = sink

    async def post_order(self, order: AnyOrder) -> None:
        self._registry.validate_account(order.account_id)

        payload = BybitOrderRequest.post_request(order)
        try:
            await self._http.post_order(payload)
        # TODO: привести Bybit*Error к единому GatewayError доменному
        # и продумать поведение движка на различные ошибки
        except BybitHttpError as exc:
            # Коды Bybit API >= 10000 (кроме 10006 rate limit) означают
            # бизнес-отказ биржи. Транспортные/HTTP ошибки пробрасываем
            # наверх, так как ордер мог успеть встать в стакан.
            if exc.code < 10000 or exc.code == 10006:
                raise

            # code > 10000 - ордер отклонен
            rejected = (
                order.reject()
                if order.status.can_set(OrderStatus.REJECTED)
                else order
            )
            self._sink.send_event(OrderRejected(rejected, exc.message))

    async def amend_order(self, order: AnyOrder) -> None:
        # TODO: переводить BybitHttpError в доменный GatewayOrderError

        self._registry.validate_account(order.account_id)
        payload = BybitOrderRequest.amend_request(order)
        await self._http.amend_order(payload)

    async def cancel_order(self, order: AnyOrder) -> None:
        # TODO: переводить BybitHttpError в доменный GatewayOrderError

        self._registry.validate_account(order.account_id)
        payload = BybitOrderRequest.cancel_request(order)
        await self._http.cancel_order(payload)
