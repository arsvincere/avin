# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.core.bus import Bus
from avin.core.types import unpack_types
from avin.domain.event.port import BalanceEvent, BalanceUpdated
from avin.runtime.state.facade import State


class BalanceHandler:
    def __init__(self, bus: Bus, state: State) -> None:
        self._bus = bus
        self._state = state

        self._register_bus()

    def shutdown(self) -> None:
        events = unpack_types(BalanceEvent)
        for event in events:
            self._bus.unregister(event)

    def _register_bus(self) -> None:
        self._bus.register(BalanceUpdated, self._on_balance_updated)
        self._bus.check_group(BalanceEvent)

    def _on_balance_updated(self, event: BalanceUpdated) -> None:
        account = self._state.account.require(event.account_id)
        account = account.set_balance(event.balance)
        self._state.account.put(account)

        self._bus.publish(event)
