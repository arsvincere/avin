# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

from avin.core.bus import Bus
from avin.core.types import unpack_types
from avin.domain.account.account import Account
from avin.domain.command.asset import (
    LoadUserWatchlists,
    LoadWatchlist,
    WatchlistCommand,
)
from avin.domain.event.asset import UserWatchlistsLoaded, WatchlistLoaded
from avin.gateway.protocol import Gateway
from avin.runtime.context import Context

log = logging.getLogger(__name__)

type Connection = tuple[Gateway, tuple[Account, ...]]


class WatchlistHandler:
    def __init__(
        self,
        ctx: Context,
        bus: Bus,
    ) -> None:
        self._ctx = ctx
        self._bus = bus

        self._register_handlers()

    async def shutdown(self) -> None:
        commands = unpack_types(WatchlistCommand)
        for cmd in commands:
            self._bus.unregister(cmd)

    def _register_handlers(self) -> None:
        self._bus.register(LoadUserWatchlists, self._on_load_user_watchlists)
        self._bus.register(LoadWatchlist, self._on_load_watchlist)
        self._bus.check_group(WatchlistCommand)

    def _on_load_user_watchlists(self, cmd: LoadUserWatchlists) -> None:
        log.debug(f"WatchlistHandler: {cmd}")
        names = self._ctx.svc.watchlist.names()
        self._bus.publish(UserWatchlistsLoaded(names))

    def _on_load_watchlist(self, cmd: LoadWatchlist) -> None:
        log.debug(f"WatchlistHandler: {cmd}")
        wl = self._ctx.svc.watchlist.load(cmd.name)
        self._bus.publish(WatchlistLoaded(wl))
