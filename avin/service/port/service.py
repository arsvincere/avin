# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.account.venue import Venue
from avin.domain.data.provider import Provider
from avin.domain.event.protocol import EventSink
from avin.domain.port.cache import InstrumentsCache
from avin.domain.port.exec import ExecPort
from avin.domain.port.history import HistoryPort
from avin.domain.port.port import Port
from avin.domain.port.stream import StreamPort
from avin.transport.bybit.facade import BybitPort
from avin.workspace.root import Workspace


class PortService:
    def __init__(self, wsp: Workspace) -> None:
        self._wsp = wsp
        self._cache = None

    def history_port(self, provider: Provider) -> HistoryPort:
        return self._create_by_provider(provider, sink=None)

    def stream_port(self, provider: Provider, sink: EventSink) -> StreamPort:
        return self._create_by_provider(provider, sink)

    def exec_port(self, venue: Venue, sink: EventSink) -> ExecPort:
        return self._create_by_venue(venue, sink)

    def port(self, venue: Venue, sink: EventSink) -> Port:
        return self._create_by_venue(venue, sink)

    def set_cache(self, cache: InstrumentsCache) -> None:
        self._cache = cache

    def _create_by_provider(
        self, provider: Provider, sink: EventSink | None
    ) -> Port:
        match provider:
            case Provider.BYBIT:
                return BybitPort(
                    api_key=self._wsp.secret.bybit_api_key,
                    api_secret=self._wsp.secret.bybit_api_secret,
                    sink=None,
                    cache=self._cache,
                )
            case Provider.TBANK:
                raise NotImplementedError("T-Bank port is not implemented")
            case Provider.MOEXALGO:
                raise NotImplementedError("MOEXALGO port is not implemented")

    def _create_by_venue(self, venue: Venue, sink: EventSink) -> Port:
        match venue:
            case Venue.BYBIT:
                return BybitPort(
                    api_key=self._wsp.secret.bybit_api_key,
                    api_secret=self._wsp.secret.bybit_api_secret,
                    sink=sink,
                    cache=self._cache,
                )
            case Venue.TBANK:
                raise NotImplementedError("T-Bank port is not implemented")
