# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import cast

from avin.core.bus import Bus
from avin.domain.event.account import BalancesSynced
from avin.domain.event.chart import ChartChanged
from avin.domain.event.session import VenueChanged
from avin.domain.market.venue import Venue
from avin.domain.time.timeframe import TimeFrame
from avin.tool.terminal.outbox import TerminalOutbox
from avin.tool.terminal.session import TerminalSession
from tests._factories.market import make_chart


class _StubSession:
    def __init__(self, active_iid: str, active_tf: TimeFrame) -> None:
        self.active_iid = active_iid
        self.active_tf = active_tf

    def is_active_chart_event(self, event: ChartChanged) -> bool:
        return (
            str(event.chart.iid) == self.active_iid
            and event.chart.tf is self.active_tf
        )


def test_terminal_outbox_lifecycle_and_chart_filtering() -> None:
    bus = Bus()
    stub_session = _StubSession("BYBIT.PERPETUAL.BTCUSDT", TimeFrame.H1)
    outbox = TerminalOutbox(bus, cast(TerminalSession, stub_session))

    assert outbox.is_closed is True
    assert outbox.is_empty is True

    # До start() события не попадают в очередь
    outbox.send_event(VenueChanged(Venue.BYBIT))
    assert outbox.is_empty is True

    outbox.start()
    outbox.start()  # повторный start — no-op
    assert outbox.is_closed is False

    # Обычные события пробрасываются напрямую из Bus
    ev_venue = VenueChanged(Venue.BYBIT)
    ev_bal = BalancesSynced([])
    bus.publish(ev_venue)
    bus.publish(ev_bal)

    # ChartEvent фильтруется через session.is_active_chart_event
    active_chart = make_chart(iid="BYBIT.PERPETUAL.BTCUSDT", tf=TimeFrame.H1)
    other_chart = make_chart(iid="BYBIT.PERPETUAL.ETHUSDT", tf=TimeFrame.H1)
    ev_chart_ok = ChartChanged(active_chart)
    ev_chart_skip = ChartChanged(other_chart)

    bus.publish(ev_chart_skip)
    bus.publish(ev_chart_ok)

    assert outbox.is_empty is False
    assert list(outbox.drain_events()) == [ev_venue, ev_bal, ev_chart_ok]
    assert outbox.is_empty is True

    # Проверка clear()
    bus.publish(ev_venue)
    outbox.clear()
    assert outbox.is_empty is True

    # После stop() отписывается от Bus
    outbox.stop()
    outbox.stop()  # повторный stop — no-op
    assert outbox.is_closed is True

    bus.publish(ev_venue)
    assert outbox.is_empty is True
