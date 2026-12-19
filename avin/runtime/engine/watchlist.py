# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

from avin.core.bus import Bus
from avin.domain.account.account import Account
from avin.domain.command.instrument import LoadUserWatchlists, LoadWatchlist
from avin.domain.event.instrument import UserWatchlistsLoaded, WatchlistLoaded
from avin.gateway.protocol import Gateway
from avin.runtime.context import Context

log = logging.getLogger(__name__)

type Connection = tuple[Gateway, tuple[Account, ...]]


class WatchlistEngine:
    def __init__(
        self,
        ctx: Context,
        bus: Bus,
    ) -> None:
        self._ctx = ctx
        self._bus = bus

        self._register_handlers()

    async def shutdown(self) -> None:
        pass

    def _register_handlers(self) -> None:
        self._bus.register(LoadUserWatchlists, self._on_load_user_watchlists)
        self._bus.register(LoadWatchlist, self._on_load_watchlist)

    def _on_load_user_watchlists(self, event: LoadUserWatchlists) -> None:
        log.debug(f"WatchlistEngine: {event}")
        names = self._ctx.svc.watchlist.names()
        self._bus.publish(UserWatchlistsLoaded(names))

    def _on_load_watchlist(self, event: LoadWatchlist) -> None:
        log.debug(f"WatchlistEngine: {event}")
        wl = self._ctx.svc.watchlist.load(event.name)
        self._bus.publish(WatchlistLoaded(wl))
