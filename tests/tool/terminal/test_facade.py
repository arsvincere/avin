# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import threading

import pytest
from avin.domain.command.chart import SelectTimeFrame
from avin.domain.market.venue import Venue
from avin.domain.time.timeframe import TimeFrame
from avin.runtime.context import Context
from avin.tool.terminal.facade import Terminal
from avin.workspace.terminal.session import TerminalSessionData
from tests._fixtures.gateway import FakeGateway


def test_terminal_facade_lifecycle(
    tmp_ctx: Context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        tmp_ctx.svc.gateway,
        "gateway",
        lambda venue, sink: FakeGateway(venue=venue),
    )

    data = TerminalSessionData(
        name="ui_test",
        venue=Venue.BYBIT,
        account=None,
        watchlist=None,
        iid=None,
        tf=TimeFrame.H1,
        bars_count=10,
        tick_days=0,
    )
    term = Terminal(tmp_ctx, session_data=data)

    assert term.session.name == "ui_test"
    assert term.state.account.current is None
    assert term.inbox is not None
    assert term.outbox is not None

    term.start(lambda: None)
    try:
        term.inbox.send_command(SelectTimeFrame(TimeFrame.M15))
        threading.Event().wait(timeout=0.05)
        assert term.session.tf is TimeFrame.M15
    finally:
        term.stop()
