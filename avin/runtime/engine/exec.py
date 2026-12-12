# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable, Coroutine
from typing import Any

from avin.core.bus import Bus
from avin.domain.account.position import Position
from avin.domain.command.account import (
    SelectAccount,
    SyncAccount,
    SyncBalances,
    SyncOrders,
    SyncPositions,
)
from avin.domain.command.order import (
    AmendOrder,
    CancelAllOrders,
    CancelOrder,
    CancelOrders,
    PostOrder,
)
from avin.domain.command.position import (
    CloseAllPositions,
    ClosePosition,
)
from avin.domain.event.account import (
    AccountSynced,
    BalancesSynced,
    OrdersSynced,
    PositionsSynced,
)
from avin.domain.event.order import (
    FillEvent,
    OrderAmended,
    OrderCanceled,
    OrderFilled,
    OrderPosted,
    OrderRejected,
)
from avin.domain.event.position import (
    PositionClosed,
    PositionOpened,
    PositionUpdated,
)
from avin.domain.id import Id
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.order.limit import LimitOrder
from avin.domain.order.order import AnyOrder, Order
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.gateway.protocol import ExecGate
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)

type Spawner = Callable[[Coroutine[Any, Any, None]], None]


class ExecEngine:
    def __init__(
        self,
        bus: Bus,
        state: State,
        spawn: Spawner,
        gateway: ExecGate | None,
    ) -> None:
        self._bus = bus
        self._state = state
        self._spawn = spawn
        self._gw = gateway
        self._new_orders: dict[Id, AnyOrder] = {}

        self._register_handlers()

    def set_gateway(self, gateway: ExecGate | None) -> None:
        self._gw = gateway

    def reset(self) -> None:
        self._new_orders.clear()

    async def sync(self) -> None:
        if self._gw is None:
            # TODO: продумать поведение при self._gw is None
            return

        account = self._state.account.require()

        balances, orders, positions = await asyncio.gather(
            self._gw.fetch_balances(),
            self._gw.fetch_open_orders(),
            self._gw.fetch_positions(),
        )

        account.balances.clear()
        for money in balances:
            account.set_balance(money)

        account.orders.clear()
        for order in orders:
            account.set_order(order)

        account.positions.clear()
        for pos in positions:
            account.set_position(pos)

        self._bus.publish(AccountSynced(account))

    async def sync_balances(self) -> None:
        if self._gw is None:
            # TODO: продумать поведение при self._gw is None
            return

        account = self._state.account.require()

        balances = await self._gw.fetch_balances()
        account.balances.clear()
        for money in balances:
            account.set_balance(money)

        self._bus.publish(BalancesSynced(balances))

    async def sync_orders(self) -> None:
        if self._gw is None:
            # TODO: продумать поведение при self._gw is None
            return

        account = self._state.account.require()

        orders = await self._gw.fetch_open_orders()
        account.orders.clear()
        for order in orders:
            account.set_order(order)

        self._bus.publish(OrdersSynced(orders))

    async def sync_positions(self) -> None:
        if self._gw is None:
            # TODO: продумать поведение при self._gw is None
            return

        account = self._state.account.require()

        positions = await self._gw.fetch_positions()
        account.positions.clear()
        for pos in positions:
            account.set_position(pos)

        self._bus.publish(PositionsSynced(positions))

    def _register_handlers(self) -> None:
        # command account
        self._bus.register(SelectAccount, self._on_select_account)
        self._bus.register(SyncAccount, self._on_sync_account)
        self._bus.register(SyncBalances, self._on_sync_balances)
        self._bus.register(SyncOrders, self._on_sync_orders)
        self._bus.register(SyncPositions, self._on_sync_positions)

        # command order
        self._bus.register(PostOrder, self._on_post_order)
        self._bus.register(AmendOrder, self._on_amend_order)
        self._bus.register(CancelOrder, self._on_cancel_order)
        self._bus.register(CancelOrders, self._on_cancel_orders)
        self._bus.register(CancelAllOrders, self._on_cancel_all_orders)

        # command position
        self._bus.register(ClosePosition, self._on_close_position)
        self._bus.register(CloseAllPositions, self._on_close_all_positions)

        # event order
        self._bus.register(OrderPosted, self._on_order_posted)
        self._bus.register(OrderAmended, self._on_order_amended)
        self._bus.register(FillEvent, self._on_fill_event)
        self._bus.register(OrderFilled, self._on_order_filled)
        self._bus.register(OrderCanceled, self._on_order_canceled)
        self._bus.register(OrderRejected, self._on_order_rejected)

        # event position
        self._bus.register(PositionOpened, self._on_position_opened)
        self._bus.register(PositionUpdated, self._on_position_updated)
        self._bus.register(PositionClosed, self._on_position_closed)

    def _on_select_account(self, _cmd: SelectAccount) -> None:
        raise NotImplementedError()

    def _on_sync_account(self, _cmd: SyncAccount) -> None:
        self._spawn(self.sync())

    def _on_sync_balances(self, _cmd: SyncBalances) -> None:
        self._spawn(self.sync_balances())

    def _on_sync_orders(self, _cmd: SyncOrders) -> None:
        self._spawn(self.sync_orders())

    def _on_sync_positions(self, _cmd: SyncPositions) -> None:
        self._spawn(self.sync_positions())

    def _on_post_order(self, cmd: PostOrder) -> None:
        self._spawn(self._exec_post(cmd))

    def _on_amend_order(self, cmd: AmendOrder) -> None:
        self._spawn(self._exec_amend(cmd))

    def _on_cancel_order(self, cmd: CancelOrder) -> None:
        self._spawn(self._exec_cancel(cmd))

    def _on_cancel_orders(self, cmd: CancelOrders) -> None:
        self._spawn(self._exec_cancel_for_iid(cmd.iid))

    def _on_cancel_all_orders(self, _cmd: CancelAllOrders) -> None:
        self._spawn(self._exec_cancel_all())

    def _on_close_position(self, cmd: ClosePosition) -> None:
        pos = self._state.account.position(cmd.iid)
        if pos is None:
            return

        order = Order.market(
            iid=pos.iid,
            side=pos.dir.exit_side,
            qty=pos.qty,
            reduce_only=True,
        )
        self._spawn(self._exec_post(PostOrder(order)))

    def _on_close_all_positions(self, _cmd: CloseAllPositions) -> None:
        for pos in self._state.account.positions():
            order = Order.market(
                iid=pos.iid,
                side=pos.dir.exit_side,
                qty=pos.qty,
                reduce_only=True,
            )
            self._spawn(self._exec_post(PostOrder(order)))

    async def _exec_post(self, cmd: PostOrder) -> None:
        if self._gw is None:
            # TODO: продумать поведение при self._gw is None
            return

        order = cmd.order
        self._new_orders[order.id] = order

        try:
            await self._gw.post_order(cmd)
        except Exception as exc:
            self._new_orders.pop(order.id, None)
            order.reject()
            self._bus.publish(OrderRejected(order.id, str(exc)))
            raise

    async def _exec_amend(self, cmd: AmendOrder) -> None:
        if self._gw is None:
            # TODO: продумать поведение при self._gw is None
            return

        await self._gw.amend_order(cmd)

    async def _exec_cancel(self, cmd: CancelOrder) -> None:
        if self._gw is None:
            # TODO: продумать поведение при self._gw is None
            return

        await self._gw.cancel_order(cmd)

    async def _exec_cancel_for_iid(self, iid: InstrumentId) -> None:
        gw = self._require_gw()
        cmds = [
            CancelOrder(order)
            for order in self._state.account.orders_for(iid)
            if order.is_open
        ]
        if cmds:
            await asyncio.gather(*(gw.cancel_order(cmd) for cmd in cmds))

    async def _exec_cancel_all(self) -> None:
        gw = self._require_gw()
        cmds = [
            CancelOrder(order)
            for order in self._state.account.orders()
            if order.is_open
        ]
        if cmds:
            await asyncio.gather(*(gw.cancel_order(cmd) for cmd in cmds))

    def _require_gw(self) -> ExecGate:
        if self._gw is None:
            raise RuntimeError("Gateway is not connected")

        return self._gw

    def _on_order_posted(self, event: OrderPosted) -> None:
        account = self._state.account.require()
        order_id = event.order_id

        new_order = self._new_orders.pop(order_id, None)
        if new_order is not None:
            new_order.post(event.ext_id)
            account.set_order(new_order)
            self._bus.publish(event)
            return

        active = account.order(order_id)
        if active is None:
            self._handle_desync(order_id, "OrderPosted")
            return

        _apply_amend(active, event.qty, event.price, event.stop_price)
        self._bus.publish(
            OrderAmended(
                order_id=order_id,
                qty=event.qty,
                price=event.price,
                stop_price=event.stop_price,
            )
        )

    def _on_order_amended(self, event: OrderAmended) -> None:
        account = self._state.account.require()
        active = account.order(event.order_id)
        if active is None:
            self._handle_desync(event.order_id, "OrderAmended")
            return

        _apply_amend(active, event.qty, event.price, event.stop_price)
        self._bus.publish(event)

    def _on_fill_event(self, event: FillEvent) -> None:
        account = self._state.account.require()
        order = self._find_order(event.order_id)
        if order is None:
            self._handle_desync(event.order_id, "FillEvent")
            return

        order.apply_fill(event.fill)
        if order.is_closed:
            self._new_orders.pop(event.order_id, None)
            account.remove_order(event.order_id)

        self._bus.publish(event)

    def _on_order_filled(self, event: OrderFilled) -> None:
        account = self._state.account.require()
        order = self._find_order(event.order_id)
        if order is None:
            return

        self._new_orders.pop(event.order_id, None)
        account.remove_order(event.order_id)
        self._bus.publish(event)

    def _on_order_canceled(self, event: OrderCanceled) -> None:
        account = self._state.account.require()
        order = self._find_order(event.order_id)
        if order is None:
            self._handle_desync(event.order_id, "OrderCanceled")
            return

        order.cancel()
        self._new_orders.pop(event.order_id, None)
        account.remove_order(event.order_id)
        self._bus.publish(event)

    def _on_order_rejected(self, event: OrderRejected) -> None:
        account = self._state.account.require()
        order = self._find_order(event.order_id)
        if order is None:
            self._handle_desync(event.order_id, "OrderRejected")
            return

        order.reject()
        self._new_orders.pop(event.order_id, None)
        account.remove_order(event.order_id)
        self._bus.publish(event)

    def _on_position_opened(self, event: PositionOpened) -> None:
        self._upsert_position(event.position)

    def _on_position_updated(self, event: PositionUpdated) -> None:
        self._upsert_position(event.position)

    def _on_position_closed(self, event: PositionClosed) -> None:
        account = self._state.account.require()
        if account.position(event.iid) is None:
            return

        account.remove_position(event.iid)
        self._bus.publish(event)

    def _find_order(self, order_id: Id) -> AnyOrder | None:
        order = self._state.account.order(order_id)
        if order is not None:
            return order

        return self._new_orders.get(order_id)

    def _upsert_position(self, pos: Position) -> None:
        account = self._state.account.require()
        current = account.position(pos.iid)

        if current is None:
            account.set_position(pos)
            self._bus.publish(PositionOpened(pos))
            return

        if current != pos:
            account.set_position(pos)
            self._bus.publish(PositionUpdated(pos))

    def _handle_desync(self, order_id: Id, event_name: str) -> None:
        log.error(
            f"Order {order_id} not found on {event_name}, syncing account"
        )
        self._spawn(self.sync())


def _apply_amend(
    order: AnyOrder,
    qty: Quantity | None,
    price: Price | None,
    stop_price: Price | None,
) -> None:
    new_qty = qty if qty is not None and qty != order.qty else None

    match order:
        case LimitOrder():
            new_price = (
                price if price is not None and price != order.price else None
            )
            if new_qty is not None or new_price is not None:
                order.amend(qty=new_qty, price=new_price)

        case StopOrder():
            new_stop = (
                stop_price
                if stop_price is not None and stop_price != order.stop_price
                else None
            )
            if new_qty is not None or new_stop is not None:
                order.amend(qty=new_qty, stop_price=new_stop)

        case StopLimitOrder():
            new_stop = (
                stop_price
                if stop_price is not None and stop_price != order.stop_price
                else None
            )
            new_exec = (
                price
                if price is not None and price != order.exec_price
                else None
            )
            if (
                new_qty is not None
                or new_stop is not None
                or new_exec is not None
            ):
                order.amend(
                    qty=new_qty,
                    stop_price=new_stop,
                    exec_price=new_exec,
                )
