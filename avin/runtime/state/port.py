# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Iterable

from avin.domain.account.venue import Venue
from avin.domain.data.provider import Provider
from avin.domain.port.exec import ExecPort
from avin.domain.port.history import HistoryPort
from avin.domain.port.port import Port
from avin.domain.port.stream import StreamPort


class PortState:
    def __init__(self) -> None:
        self._ports: dict[Venue, Port] = {}

    def get(self, venue: Venue) -> Port | None:
        return self._ports.get(venue, None)

    def put(self, port: Port) -> None:
        self._ports[port.venue] = port

    def remove(self, venue: Venue) -> None:
        self._ports.pop(venue, None)

    def list(self) -> Iterable[Port]:
        return self._ports.values()

    def require(self, venue: Venue) -> Port:
        port = self._ports.get(venue, None)
        if port is None:
            raise LookupError(f"Port for {venue} not found")

        return port

    def history_port(self, provider: Provider) -> HistoryPort:
        for _venue, port in self._ports.items():
            if port.provider is provider:
                return port

        raise LookupError(f"Port for {provider} not found")

    def stream_port(self, provider: Provider) -> StreamPort:
        for _venue, port in self._ports.items():
            if port.provider is provider:
                return port

        raise LookupError(f"Port for {provider} not found")

    def exec_port(self, venue: Venue) -> ExecPort:
        return self.require(venue)

    def clear(self) -> None:
        self._ports.clear()
