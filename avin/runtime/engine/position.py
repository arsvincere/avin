import logging

from avin.core.bus import Bus
from avin.domain.account.position import Position
from avin.domain.command.order import PostOrder
from avin.domain.command.position import (
    CloseAllPositions,
    ClosePosition,
)
from avin.domain.event.position import (
    PositionClosed,
    PositionOpened,
    PositionUpdated,
)
from avin.domain.order.order import Order
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)


class PositionEngine:
    def __init__(
        self,
        bus: Bus,
        state: State,
    ) -> None:
        self._bus = bus
        self._state = state

        self._bus.register(ClosePosition, self._on_close_position)
        self._bus.register(CloseAllPositions, self._on_close_all_positions)

        self._bus.register(PositionOpened, self._on_position_opened)
        self._bus.register(PositionUpdated, self._on_position_updated)
        self._bus.register(PositionClosed, self._on_position_closed)

    def _on_close_position(self, cmd: ClosePosition) -> None:
        account = self._state.venue.single_account
        if account is None:
            log.warning("Cannot close position: no single account")
            return

        position = account.position(cmd.iid)
        if position is None:
            log.warning("Position not found: %s", cmd.iid)
            return

        self._close_position(position)

    def _on_close_all_positions(
        self,
        cmd: CloseAllPositions,
    ) -> None:
        account = self._state.venue.single_account
        if account is None:
            log.warning("Cannot close positions: no single account")
            return

        for position in account.positions():
            self._close_position(position)

    def _close_position(self, position: Position) -> None:
        order = Order.market(
            iid=position.iid,
            side=position.dir.exit_side,
            qty=position.qty,
            reduce_only=True,
        )
        self._bus.send(PostOrder(order))

    def _on_position_opened(self, event: PositionOpened) -> None:
        self._upsert_position(event.position)

    def _on_position_updated(self, event: PositionUpdated) -> None:
        self._upsert_position(event.position)

    def _on_position_closed(self, event: PositionClosed) -> None:
        account = self._state.venue.single_account
        if account is None:
            return

        if account.position(event.iid) is None:
            return

        account.remove_position(event.iid)
        self._bus.publish(event)

    def _upsert_position(self, position: Position) -> None:
        account = self._state.venue.single_account
        if account is None:
            log.warning("Cannot update position: no single account")
            return

        current = account.position(position.iid)

        if current is None:
            account.set_position(position)
            self._bus.publish(PositionOpened(position))

        elif current != position:
            account.set_position(position)
            self._bus.publish(PositionUpdated(position))
