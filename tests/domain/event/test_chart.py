# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.event.chart import (
    ChartBackFilled,
    ChartChanged,
    ChartNewBar,
    ChartUpdBar,
)
from tests._factories.market import make_bar, make_bars, make_chart


def test_chart_events_creation_and_immutability() -> None:
    chart = make_chart()
    bar = make_bar()
    bars = make_bars(2)

    ev_changed = ChartChanged(chart=chart)
    ev_new = ChartNewBar(chart=chart, bar=bar)
    ev_upd = ChartUpdBar(chart=chart, bar=bar)
    ev_backfill = ChartBackFilled(chart=chart, bars=bars)

    assert ev_changed.chart is chart
    assert ev_new.chart is chart
    assert ev_new.bar == bar
    assert ev_upd.chart is chart
    assert ev_upd.bar == bar
    assert ev_backfill.chart is chart
    assert list(ev_backfill.bars) == bars

    with pytest.raises(AttributeError):
        ev_new.bar = bar  # type: ignore[misc]
