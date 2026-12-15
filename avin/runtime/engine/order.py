import asyncio
import logging

from avin.core.bus import Bus
from avin.domain.command.account import SyncAccounts
from avin.domain.command.order import (
    AmendOrder,
    CancelAllOrders,
    CancelOrder,
    CancelOrders,
    PostOrder,
)
from avin.domain.event.order import (
    OrderAmended,
    OrderCanceled,
    OrderFilled,
    OrderPosted,
    OrderRejected,
)
from avin.domain.order.order import AnyOrder
from avin.runtime.kernel.task import Spawner
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)


class OrderEngine:
    def __init__(
        self,
        bus: Bus,
        state: State,
        spawn: Spawner,
    ) -> None:
        self._bus = bus
        self._state = state
        self._spawn = spawn

        self._register_handlers()

    def _register_handlers(self) -> None:
        self._bus.register(PostOrder, self._on_post_order)
        self._bus.register(AmendOrder, self._on_amend_order)
        self._bus.register(CancelOrder, self._on_cancel_order)
        self._bus.register(CancelOrders, self._on_cancel_orders)
        self._bus.register(CancelAllOrders, self._on_cancel_all_orders)

        self._bus.register(OrderPosted, self._on_order_posted)
        self._bus.register(OrderAmended, self._on_order_amended)
        self._bus.register(OrderFilled, self._on_order_filled)
        self._bus.register(OrderCanceled, self._on_order_canceled)
        self._bus.register(OrderRejected, self._on_order_rejected)

    def _on_post_order(self, cmd: PostOrder) -> None:
        gateway = self._state.venue.gateway
        account = self._state.venue.single_account

        if gateway is None or account is None:
            log.warning("Cannot post order: no connected single account")
            return

        order = cmd.order

        if account.order(order.id) is not None:
            log.warning("Order already registered: %s", order.id)
            return

        account.set_order(order)

        self._spawn(
            gateway.post_order(cmd),
            lambda task: self._on_post_done(order, task),
        )

    def _on_post_done(
        self,
        order: AnyOrder,
        task: asyncio.Task[None],
    ) -> None:
        if task.cancelled():
            log.debug("Order submission cancelled: %s", order.id)
            return

        if (exc := task.exception()) is not None:
            log.error(
                "Order submission failed: %s: %s",
                order.id,
                exc,
            )

    def _on_amend_order(self, cmd: AmendOrder) -> None:
        gateway = self._state.venue.gateway
        if gateway is None:
            log.warning("Cannot amend order: no venue connected")
            return

        self._spawn(gateway.amend_order(cmd))

    def _on_cancel_order(self, cmd: CancelOrder) -> None:
        gateway = self._state.venue.gateway
        if gateway is None:
            log.warning("Cannot cancel order: no venue connected")
            return

        self._spawn(gateway.cancel_order(cmd))

    def _on_cancel_orders(self, cmd: CancelOrders) -> None:
        account = self._state.venue.single_account
        if account is None:
            return

        for order in account.orders_for(cmd.iid):
            if order.is_open and order.ext_id is not None:
                self._bus.send(CancelOrder(order))

    def _on_cancel_all_orders(self, cmd: CancelAllOrders) -> None:
        account = self._state.venue.single_account
        if account is None:
            return

        for order in account.orders():
            if order.is_open and order.ext_id is not None:
                self._bus.send(CancelOrder(order))

    # ── Events ───────────────────────────────────────────────

    def _on_order_posted(self, event: OrderPosted) -> None:
        account = self._state.venue.single_account
        if account is None:
            return

        order = account.order(event.order_id)
        if order is None:
            self._handle_desync(event)
            return

        if order.ext_id is None:
            order.post(event.ext_id)
            self._bus.publish(event)
            return

        if _apply_amend(
            order,
            event.qty,
            event.price,
            event.stop_price,
        ):
            self._bus.publish(
                OrderAmended(
                    order_id=event.order_id,
                    qty=event.qty,
                    price=event.price,
                    stop_price=event.stop_price,
                )
            )

    def _on_order_amended(self, event: OrderAmended) -> None:
        account = self._state.venue.single_account
        if account is None:
            return

        order = account.order(event.order_id)
        if order is None:
            self._handle_desync(event)
            return

        if _apply_amend(
            order,
            event.qty,
            event.price,
            event.stop_price,
        ):
            self._bus.publish(event)

    def _on_order_filled(self, event: OrderFilled) -> None:
        account = self._state.venue.single_account
        if account is None:
            return

        order = account.order(event.order_id)
        if order is None:
            return

        order.mark_filled()
        account.remove_order(order.id)

        self._bus.publish(event)

    def _on_order_canceled(self, event: OrderCanceled) -> None:
        account = self._state.venue.single_account
        if account is None:
            return

        order = account.order(event.order_id)
        if order is None:
            return

        order.cancel()
        account.remove_order(order.id)

        self._bus.publish(event)

    def _on_order_rejected(self, event: OrderRejected) -> None:
        account = self._state.venue.single_account
        if account is None:
            return

        order = account.order(event.order_id)
        if order is None:
            return

        order.reject()
        account.remove_order(order.id)

        self._bus.publish(event)

    def _handle_desync(
        self,
        event: OrderPosted | OrderAmended,
    ) -> None:
        log.warning(
            "Order %s not found on %s, syncing accounts",
            event.order_id,
            type(event).__name__,
        )

        self._bus.send(SyncAccounts())
