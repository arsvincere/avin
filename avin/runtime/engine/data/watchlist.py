# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.core.bus import Bus
from avin.core.types import unpack_types
from avin.domain.command.asset import (
    LoadUserWatchlists,
    LoadWatchlist,
    WatchlistCommand,
)
from avin.domain.event.asset import UserWatchlistsLoaded, WatchlistLoaded
from avin.runtime.context import Context


class WatchlistHandler:
    def __init__(
        self,
        ctx: Context,
        bus: Bus,
    ) -> None:
        self._ctx = ctx
        self._bus = bus

        self._register_bus()

    def shutdown(self) -> None:
        commands = unpack_types(WatchlistCommand)
        for cmd in commands:
            self._bus.unregister(cmd)

    def _register_bus(self) -> None:
        self._bus.register(LoadUserWatchlists, self._on_load_user_watchlists)
        self._bus.register(LoadWatchlist, self._on_load_watchlist)
        self._bus.check_group(WatchlistCommand)

    def _on_load_user_watchlists(self, cmd: LoadUserWatchlists) -> None:
        names = self._ctx.svc.watchlist.names()
        self._bus.publish(UserWatchlistsLoaded(names))

    def _on_load_watchlist(self, cmd: LoadWatchlist) -> None:
        wl = self._ctx.svc.watchlist.load(cmd.name)
        self._bus.publish(WatchlistLoaded(wl))
