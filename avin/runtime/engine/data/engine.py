# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

from avin.core.bus import Bus
from avin.runtime.context import Context
from avin.runtime.engine.data.asset import AssetHandler
from avin.runtime.engine.data.chart import ChartHandler
from avin.runtime.engine.data.subscription import SubscriptionHandler
from avin.runtime.engine.data.watchlist import WatchlistHandler
from avin.runtime.kernel.protocol import Spawner
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)


class DataEngine:
    def __init__(
        self,
        ctx: Context,
        bus: Bus,
        state: State,
        spawn: Spawner,
    ) -> None:
        self._watchlist = WatchlistHandler(ctx, bus)
        self._asset = AssetHandler(ctx, bus, state)
        self._chart = ChartHandler(bus, state, spawn)
        self._subscription = SubscriptionHandler(bus, state, spawn)

    def shutdown(self) -> None:
        log.debug("DataEngine.shutdown()")

        self._watchlist.shutdown()
        self._asset.shutdown()
        self._chart.shutdown()
        self._subscription.shutdown()
