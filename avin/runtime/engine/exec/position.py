# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

from avin.core.bus import Bus
from avin.core.types import unpack_types
from avin.domain.account.position import Position
from avin.domain.command.port import (
    CloseAllPositions,
    ClosePosition,
    PositionCommand,
    PostOrder,
)
from avin.domain.event.port import (
    PositionClosed,
    PositionEvent,
    PositionOpened,
    PositionUpdated,
)
from avin.domain.order.order import Order
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)


class PositionHandler:
    def __init__(self, bus: Bus, state: State) -> None:
        self._bus = bus
        self._state = state

        self._register_bus()

    def shutdown(self) -> None:
        commands = unpack_types(PositionCommand)
        for cmd in commands:
            self._bus.unregister(cmd)

        events = unpack_types(PositionEvent)
        for event in events:
            self._bus.unregister(event)

    def _register_bus(self) -> None:
        # events
        self._bus.register(PositionOpened, self._on_position_opened)
        self._bus.register(PositionUpdated, self._on_position_updated)
        self._bus.register(PositionClosed, self._on_position_closed)
        self._bus.check_group(PositionEvent)

        # commands
        self._bus.register(ClosePosition, self._on_close_position)
        self._bus.register(CloseAllPositions, self._on_close_all_positions)
        self._bus.check_group(PositionCommand)

    def _on_position_opened(self, event: PositionOpened) -> None:
        pos = event.position
        account = self._state.account.require(pos.account_id)
        account = account.set_position(pos)
        self._state.account.put(account)

        self._bus.publish(event)

    def _on_position_updated(self, event: PositionUpdated) -> None:
        pos = event.position
        account = self._state.account.require(pos.account_id)
        account = account.set_position(pos)
        self._state.account.put(account)

        self._bus.publish(event)

    def _on_position_closed(self, event: PositionClosed) -> None:
        account = self._state.account.require(event.account_id)
        account = account.remove_position(event.symbol)
        self._state.account.put(account)

        self._bus.publish(event)

    def _on_close_position(self, cmd: ClosePosition) -> None:
        account = self._state.account.require(cmd.account_id)
        pos = account.position(cmd.symbol)
        if pos is None:
            log.warning(
                "No open position for %s on %s",
                cmd.symbol,
                cmd.account_id,
            )
            return

        self._close_position(pos)

    def _on_close_all_positions(self, cmd: CloseAllPositions) -> None:
        account = self._state.account.require(cmd.account_id)
        if not account.positions:
            log.warning("No open position for %s", account.name)
            return

        for pos in account.positions:
            self._close_position(pos)

    def _close_position(self, pos: Position) -> None:
        order = Order.market(
            venue=pos.venue,
            account_id=pos.account_id,
            symbol=pos.symbol,
            side=pos.dir.exit_side,
            qty=pos.qty,
            reduce_only=True,
        )
        self._bus.send(PostOrder(order))
