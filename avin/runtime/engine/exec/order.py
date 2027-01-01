# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
import logging

from avin.core.bus import Bus
from avin.core.types import unpack_types
from avin.domain.command.port import (
    AmendOrder,
    CancelAllOrders,
    CancelOrder,
    CancelOrders,
    OrderCommand,
    PostOrder,
)
from avin.domain.event.port import (
    FillEvent,
    OrderAmended,
    OrderCanceled,
    OrderEvent,
    OrderFilled,
    OrderPosted,
    OrderRejected,
    OrderTriggered,
)
from avin.domain.order.limit import LimitOrder
from avin.domain.order.order import AnyOrder
from avin.domain.order.status import OrderStatus
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.runtime.kernel.protocol import Spawner
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)


class OrderHandler:
    def __init__(self, bus: Bus, state: State, spawn: Spawner) -> None:
        self._bus = bus
        self._state = state
        self._spawn = spawn

        self._register_bus()

    def shutdown(self) -> None:
        commands = unpack_types(OrderCommand)
        for cmd in commands:
            self._bus.unregister(cmd)

        events = unpack_types(OrderEvent)
        for event in events:
            self._bus.unregister(event)

    def _register_bus(self) -> None:
        # commands
        self._bus.register(PostOrder, self._on_post_order)
        self._bus.register(AmendOrder, self._on_amend_order)
        self._bus.register(CancelOrder, self._on_cancel_order)
        self._bus.register(CancelOrders, self._on_cancel_orders)
        self._bus.register(CancelAllOrders, self._on_cancel_all_orders)
        self._bus.check_group(OrderCommand)

        # events
        self._bus.register(FillEvent, self._on_fill)
        self._bus.register(OrderPosted, self._on_order_posted)
        self._bus.register(OrderAmended, self._on_order_amended)
        self._bus.register(OrderCanceled, self._on_order_canceled)
        self._bus.register(OrderTriggered, self._on_order_triggered)
        self._bus.register(OrderFilled, self._on_order_filled)
        self._bus.register(OrderRejected, self._on_order_rejected)
        self._bus.check_group(OrderEvent)

    # ── Commands ────────────────────────────────────────────────────────────

    def _on_post_order(self, cmd: PostOrder) -> None:
        order = cmd.order.submit()
        self._save_order(order)
        self._spawn(self._post_order(order))

    def _on_amend_order(self, cmd: AmendOrder) -> None:
        match cmd.order:
            case LimitOrder() as order:
                amended = order.amend(qty=cmd.qty, price=cmd.price)
            case StopOrder() as order:
                amended = order.amend(qty=cmd.qty, stop_price=cmd.stop_price)
            case StopLimitOrder() as order:
                amended = order.amend(
                    qty=cmd.qty,
                    stop_price=cmd.stop_price,
                    exec_price=cmd.exec_price,
                )

        self._spawn(self._amend_order(amended))

    def _on_cancel_order(self, cmd: CancelOrder) -> None:
        self._spawn(self._cancel_order(cmd.order))

    def _on_cancel_orders(self, cmd: CancelOrders) -> None:
        account = self._state.account.require(cmd.account_id)
        orders = [o for o in account.orders_for(cmd.symbol) if o.is_active]
        if not orders:
            log.warning(
                "No open orders for %s on %s",
                cmd.symbol,
                cmd.account_id,
            )
            return

        self._spawn(self._cancel_many(orders))

    def _on_cancel_all_orders(self, cmd: CancelAllOrders) -> None:
        account = self._state.account.require(cmd.account_id)
        orders = [o for o in account.orders if o.is_active]
        if not orders:
            log.warning("No open orders for %s", account.name)
            return

        self._spawn(self._cancel_many(orders))

    # ── Events ──────────────────────────────────────────────────────────────

    def _on_fill(self, event: FillEvent) -> None:
        fill = event.fill
        account = self._state.account.require(fill.account_id)
        order = account.order(fill.order_id)
        if order is None:
            log.error(
                "Fill for unknown order %s on %s",
                fill.order_id,
                fill.account_id,
            )
            return

        updated = order.apply_fill(fill)
        self._save_order(updated)
        self._bus.publish(event)

        if updated.status is OrderStatus.FILLED:
            self._bus.publish(OrderFilled(updated))

    def _on_order_posted(self, event: OrderPosted) -> None:
        self._save_order(event.order)
        self._bus.publish(event)

    def _on_order_amended(self, event: OrderAmended) -> None:
        self._save_order(event.order)
        self._bus.publish(event)

    def _on_order_canceled(self, event: OrderCanceled) -> None:
        self._save_order(event.order)
        self._bus.publish(event)

    def _on_order_triggered(self, event: OrderTriggered) -> None:
        self._save_order(event.order)
        self._bus.publish(event)

    def _on_order_filled(self, event: OrderFilled) -> None:
        self._save_order(event.order)
        self._bus.publish(event)

    def _on_order_rejected(self, event: OrderRejected) -> None:
        self._save_order(event.order)
        self._bus.publish(event)

    # ── Helpers ─────────────────────────────────────────────────────────────

    async def _post_order(self, order: AnyOrder) -> None:
        port = self._state.port.require(order.venue)
        await port.post_order(order)

    async def _amend_order(self, order: AnyOrder) -> None:
        port = self._state.port.require(order.venue)
        await port.amend_order(order)

    async def _cancel_order(self, order: AnyOrder) -> None:
        port = self._state.port.require(order.venue)
        await port.cancel_order(order)

    async def _cancel_many(self, orders: list[AnyOrder]) -> None:
        await asyncio.gather(*(self._cancel_order(order) for order in orders))

    def _save_order(self, order: AnyOrder) -> None:
        account = self._state.account.require(order.account_id)
        account = account.set_order(order)
        self._state.account.put(account)
