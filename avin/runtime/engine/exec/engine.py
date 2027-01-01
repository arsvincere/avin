# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

from avin.core.bus import Bus
from avin.runtime.context import Context
from avin.runtime.engine.exec.account import AccountHandler
from avin.runtime.engine.exec.balance import BalanceHandler
from avin.runtime.engine.exec.order import OrderHandler
from avin.runtime.engine.exec.position import PositionHandler
from avin.runtime.kernel.outbox import Outbox
from avin.runtime.kernel.protocol import Spawner
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)


class ExecEngine:
    def __init__(
        self,
        _ctx: Context,
        bus: Bus,
        state: State,
        spawn: Spawner,
        outbox: Outbox,
    ) -> None:
        self._account_handler = AccountHandler(bus, state, spawn, outbox)
        self._position_handler = PositionHandler(bus, state)
        self._order_handler = OrderHandler(bus, state, spawn)
        self._balance_handler = BalanceHandler(bus, state)

    def shutdown(self) -> None:
        log.debug("ExecEngine.shutdown()")

        self._account_handler.shutdown()
        self._position_handler.shutdown()
        self._order_handler.shutdown()
        self._balance_handler.shutdown()
