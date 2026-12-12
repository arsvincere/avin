# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.data.provider import Provider
from avin.domain.market.venue import Venue
from avin.gateway.bybit.facade import BybitGateway
from avin.service.gateway.service import GatewayService
from avin.workspace.root import Workspace
from tests._fixtures.gateway import FakeEventSink


def test_gateway_service_creates_gates_and_handles_unsupported(
    tmp_workspace: Workspace,
) -> None:
    svc = GatewayService(tmp_workspace)
    sink = FakeEventSink()

    hist = svc.history_gate(Provider.BYBIT)
    assert isinstance(hist, BybitGateway)

    stream = svc.stream_gate(Venue.BYBIT, sink)
    assert isinstance(stream, BybitGateway)

    exec_gate = svc.exec_gate(Venue.BYBIT, sink)
    assert isinstance(exec_gate, BybitGateway)

    full = svc.gateway(Venue.BYBIT, sink)
    assert isinstance(full, BybitGateway)

    with pytest.raises(NotImplementedError, match="T-Bank gateway"):
        svc.history_gate(Provider.TBANK)

    with pytest.raises(NotImplementedError, match="MOEXALGO gateway"):
        svc.history_gate(Provider.MOEXALGO)

    with pytest.raises(NotImplementedError, match="T-Bank gateway"):
        svc.gateway(Venue.TBANK, sink)
