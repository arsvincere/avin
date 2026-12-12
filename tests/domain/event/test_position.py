# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.event.position import (
    PositionClosed,
    PositionOpened,
    PositionUpdated,
)
from tests._factories.account import make_position
from tests._factories.instrument import make_iid


def test_position_events_creation_and_immutability() -> None:
    pos = make_position()
    iid = make_iid()

    ev_opened = PositionOpened(position=pos)
    ev_updated = PositionUpdated(position=pos)
    ev_closed = PositionClosed(iid=iid)

    assert ev_opened.position == pos
    assert ev_updated.position == pos
    assert ev_closed.iid == iid

    with pytest.raises(AttributeError):
        ev_closed.iid = iid  # type: ignore[misc]
