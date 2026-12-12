# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.event.market import BarEvent, TickEvent
from avin.domain.time.timeframe import TimeFrame
from tests._factories.instrument import make_iid
from tests._factories.market import make_bar, make_tick


def test_market_events_creation_and_immutability() -> None:
    iid = make_iid()
    bar = make_bar()
    tick = make_tick()

    ev_bar = BarEvent(iid=iid, tf=TimeFrame.H1, bar=bar)
    ev_tick = TickEvent(iid=iid, tick=tick)

    assert ev_bar.iid == iid
    assert ev_bar.tf is TimeFrame.H1
    assert ev_bar.bar == bar

    assert ev_tick.iid == iid
    assert ev_tick.tick == tick

    with pytest.raises(AttributeError):
        ev_bar.bar = bar  # type: ignore[misc]
