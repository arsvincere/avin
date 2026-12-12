# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.service.analytics.service import AnalyticsService
from avin.service.asset.service import AssetService
from avin.service.data.service import DataService
from avin.service.gateway.service import GatewayService
from avin.service.instruments.service import InstrumentsService
from avin.service.terminal.service import TerminalService
from avin.service.watchlist.service import WatchlistService
from avin.storage.facade import Storage
from avin.workspace.root import Workspace


class Service:
    def __init__(self, wsp: Workspace) -> None:
        self._wsp = wsp

        self._gateway: GatewayService | None = None
        self._instruments: InstrumentsService | None = None
        self._data: DataService | None = None
        self._assets: AssetService | None = None
        self._analytics: AnalyticsService | None = None
        self._watchlist: WatchlistService | None = None
        self._terminal: TerminalService | None = None

    @property
    def gateway(self) -> GatewayService:
        if self._gateway is None:
            self._gateway = GatewayService(self._wsp)

        return self._gateway

    @property
    def instruments(self) -> InstrumentsService:
        if self._instruments is None:
            storage = Storage.instrument(self._wsp.dirs.instruments)
            self._instruments = InstrumentsService(
                self._wsp, storage, self.gateway
            )

        return self._instruments

    @property
    def data(self) -> DataService:
        if self._data is None:
            storage = Storage.market_data(self._wsp.dirs.market_data)
            self._data = DataService(self._wsp, storage, self.gateway)

        return self._data

    @property
    def assets(self) -> AssetService:
        if self._assets is None:
            storage = Storage.market_data(self._wsp.dirs.market_data)
            self._assets = AssetService(storage, self.instruments)

        return self._assets

    @property
    def analytics(self) -> AnalyticsService:
        if self._analytics is None:
            storage = Storage.analytics(self._wsp.dirs.analytics)
            self._analytics = AnalyticsService(storage)

        return self._analytics

    @property
    def watchlist(self) -> WatchlistService:
        if self._watchlist is None:
            storage = Storage.watchlist(self._wsp.dirs.watchlist)
            self._watchlist = WatchlistService(storage)

        return self._watchlist

    @property
    def terminal(self) -> TerminalService:
        if self._terminal is None:
            storage = Storage.terminal(self._wsp.dirs.terminal)
            self._terminal = TerminalService(storage)

        return self._terminal
