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
from avin.service.facade import Service
from avin.service.gateway.service import GatewayService
from avin.service.instruments.service import InstrumentsService
from avin.service.terminal.service import TerminalService
from avin.service.watchlist.service import WatchlistService
from avin.workspace.root import Workspace


def test_service_facade_lazy_singletons(tmp_workspace: Workspace) -> None:
    svc = Service(tmp_workspace)

    assert isinstance(svc.gateway, GatewayService)
    assert svc.gateway is svc.gateway

    assert isinstance(svc.instruments, InstrumentsService)
    assert svc.instruments is svc.instruments

    assert isinstance(svc.data, DataService)
    assert svc.data is svc.data

    assert isinstance(svc.assets, AssetService)
    assert svc.assets is svc.assets

    assert isinstance(svc.analytics, AnalyticsService)
    assert svc.analytics is svc.analytics

    assert isinstance(svc.watchlist, WatchlistService)
    assert svc.watchlist is svc.watchlist

    assert isinstance(svc.terminal, TerminalService)
    assert svc.terminal is svc.terminal
