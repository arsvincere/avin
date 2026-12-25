# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.data.provider import Provider
from avin.domain.event.protocol import EventSink
from avin.domain.order.venue import Venue
from avin.gateway.bybit.facade import BybitGateway
from avin.gateway.protocol import (
    ExecGate,
    Gateway,
    HistoryGate,
    StreamGate,
)
from avin.workspace.root import Workspace


class GatewayService:
    def __init__(self, wsp: Workspace) -> None:
        self._wsp = wsp

    def history_gate(self, provider: Provider) -> HistoryGate:
        return self._create_by_provider(provider, sink=None)

    def stream_gate(self, provider: Provider, sink: EventSink) -> StreamGate:
        return self._create_by_provider(provider, sink)

    def exec_gate(self, venue: Venue, sink: EventSink) -> ExecGate:
        return self._create_by_venue(venue, sink)

    def gateway(self, venue: Venue, sink: EventSink) -> Gateway:
        return self._create_by_venue(venue, sink)

    def _create_by_provider(
        self, provider: Provider, sink: EventSink | None
    ) -> Gateway:
        match provider:
            case Provider.BYBIT:
                return BybitGateway(
                    api_key=self._wsp.secret.bybit_api_key,
                    api_secret=self._wsp.secret.bybit_api_secret,
                    sink=None,
                )
            case Provider.TBANK:
                raise NotImplementedError("T-Bank gateway is not implemented")
            case Provider.MOEXALGO:
                raise NotImplementedError(
                    "MOEXALGO gateway is not implemented"
                )

    def _create_by_venue(self, venue: Venue, sink: EventSink) -> Gateway:
        match venue:
            case Venue.BYBIT:
                return BybitGateway(
                    api_key=self._wsp.secret.bybit_api_key,
                    api_secret=self._wsp.secret.bybit_api_secret,
                    sink=sink,
                )
            case Venue.TBANK:
                raise NotImplementedError("T-Bank gateway is not implemented")
