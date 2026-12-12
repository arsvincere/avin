# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.command.market import (
    SubBars,
    SubscribeBook,
    SubTicks,
    UnsubBars,
    UnsubscribeBook,
    UnsubTicks,
)
from avin.domain.time.timeframe import TimeFrame
from tests._factories.instrument import make_iid


def test_market_commands_creation_keys_and_validation() -> None:
    iid = make_iid()

    sub_bars = SubBars(iid=iid, tf=TimeFrame.H1)
    unsub_bars = UnsubBars(iid=iid, tf=TimeFrame.H1)
    assert sub_bars.key() == (iid, TimeFrame.H1)
    assert unsub_bars.key() == (iid, TimeFrame.H1)

    sub_ticks = SubTicks(iid=iid)
    unsub_ticks = UnsubTicks(iid=iid)
    assert sub_ticks.iid == iid
    assert unsub_ticks.iid == iid

    sub_book = SubscribeBook(iid=iid, depth=25)
    unsub_book = UnsubscribeBook(iid=iid)
    assert sub_book.iid == iid
    assert sub_book.depth == 25
    assert unsub_book.iid == iid

    with pytest.raises(ValueError, match="Book depth must be positive"):
        SubscribeBook(iid=iid, depth=0)

    with pytest.raises(ValueError, match="Book depth must be positive"):
        SubscribeBook(iid=iid, depth=-5)

    with pytest.raises(AttributeError):
        sub_book.depth = 50  # type: ignore[misc]
