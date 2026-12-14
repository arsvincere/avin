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
from avin.domain.command.indicator import ClearIndicators
from avin.domain.event.account import AccountChanged
from avin.domain.market.venue import Venue
from avin.domain.time.timeframe import TimeFrame
from avin.runtime.context import Context
from avin.tool.terminal.actor import TerminalActor
from avin.workspace.terminal.session import TerminalSessionData
from tests._fixtures.gateway import FakeGateway


def test_terminal_actor_lifecycle_commands_and_notifications(
    tmp_ctx: Context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    gateways: list[FakeGateway] = []

    def _build_gw(venue: Venue, sink: object) -> FakeGateway:
        gw = FakeGateway(venue=venue)
        gateways.append(gw)
        return gw

    monkeypatch.setattr(tmp_ctx.svc.gateway, "gateway", _build_gw)

    data = TerminalSessionData(
        name="main",
        venue=Venue.BYBIT,
        account="Main",
        watchlist=None,
        iid=None,
        tf=TimeFrame.H1,
        bars_count=10,
        tick_days=1,
    )
    actor = TerminalActor(tmp_ctx, session_data=data)

    # stop() до start() — безопасный no-op
    actor.stop()

    assert actor.bus is not None
    assert actor.state is not None
    assert actor.session.name == "main"
    assert actor.inbox.is_closed is True
    assert actor.outbox.is_closed is True

    notified = threading.Event()
    notify_count = 0

    def _on_notify() -> None:
        nonlocal notify_count
        notify_count += 1
        notified.set()

    actor.start(_on_notify)
    try:
        # Повторный start() на уже запущенном акторе — no-op
        actor.start(_on_notify)

        assert len(gateways) == 1
        assert gateways[0].connected is True
        assert notified.wait(timeout=1.0) is True
        assert notify_count >= 1

        events = list(actor.outbox.drain_events())
        assert any(isinstance(ev, AccountChanged) for ev in events)

        # Отправляем сразу две команды пачкой -> _pump_inbox обработает
        # обе через drain_commands
        actor.inbox.send_command(SelectTimeFrame(TimeFrame.M5))
        actor.inbox.send_command(SelectTimeFrame(TimeFrame.H4))

        # Даём циклу обработать очередь команд
        deadline = threading.Event()
        deadline.wait(timeout=0.05)
        assert actor.session.tf is TimeFrame.H4

        # Проверка _on_indicator_cmd
        with pytest.raises(NotImplementedError):
            actor._on_indicator_cmd(ClearIndicators())
    finally:
        actor.stop()

    assert gateways[0].disconnected is True
    assert actor.inbox.is_closed is True
    assert actor.outbox.is_closed is True


def test_terminal_actor_with_default_data(
    tmp_ctx: Context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        tmp_ctx.svc.gateway,
        "gateway",
        lambda venue, sink: FakeGateway(venue=venue),
    )

    actor = TerminalActor(tmp_ctx, session_data=TerminalSessionData.default())
    assert actor.session.name == "default"
    assert actor.state.account.current is None
