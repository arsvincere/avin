import logging

from avin.core.bus import Bus
from avin.domain.event.order import FillEvent
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)


class FillEngine:
    def __init__(
        self,
        bus: Bus,
        state: State,
    ) -> None:
        self._bus = bus
        self._state = state

        self._bus.register(FillEvent, self._on_fill)

    def _on_fill(self, event: FillEvent) -> None:
        account = self._state.venue.single_account
        if account is None:
            log.warning("Cannot register fill: no single account")
            return

        if not account.add_fill(event.fill):
            return

        order = account.order(event.order_id)

        if order is not None and order.is_open:
            order.apply_fill(event.fill)

        self._bus.publish(event)
