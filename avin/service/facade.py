# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.service.analytics.service import AnalyticsService
from avin.service.asset.service import AssetService
from avin.service.data.service import DataService
from avin.service.instruments.service import InstrumentsService
from avin.service.port.service import PortService
from avin.service.terminal.service import TerminalService
from avin.service.watchlist.service import WatchlistService
from avin.storage.facade import Storage
from avin.workspace.root import Workspace


class Service:
    def __init__(self, wsp: Workspace) -> None:
        self._wsp = wsp

        self._port: PortService | None = None
        self._instruments: InstrumentsService | None = None
        self._data: DataService | None = None
        self._assets: AssetService | None = None
        self._analytics: AnalyticsService | None = None
        self._watchlist: WatchlistService | None = None
        self._terminal: TerminalService | None = None

    @property
    def port(self) -> PortService:
        if self._port is None:
            self._init_port_and_instruments()

        assert self._port is not None
        return self._port

    @property
    def instruments(self) -> InstrumentsService:
        if self._instruments is None:
            self._init_port_and_instruments()

        assert self._instruments is not None
        return self._instruments

    @property
    def data(self) -> DataService:
        if self._data is None:
            storage = Storage.market_data(self._wsp.dirs.market_data)
            self._data = DataService(
                self._wsp, storage, self.port, self.watchlist
            )

        return self._data

    @property
    def asset(self) -> AssetService:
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

    def _init_port_and_instruments(self) -> None:
        port_svc = PortService(self._wsp)
        storage = Storage.instrument(self._wsp.dirs.instruments)
        inst_svc = InstrumentsService(self._wsp, storage, port_svc)
        port_svc.set_cache(inst_svc)

        self._port = port_svc
        self._instruments = inst_svc
