# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec
import pytest
from avin.domain.market.venue import Venue
from avin.domain.time.timeframe import TimeFrame
from avin.workspace.terminal.session import TerminalSessionData
from tests._factories.instrument import make_iid


def test_default_and_normalization() -> None:
    default = TerminalSessionData.default()
    assert default.name == "default"
    assert default.venue is Venue.BYBIT
    assert default.account is None
    assert default.watchlist is None
    assert default.iid is None
    assert default.tf is TimeFrame.DAY
    assert default.bars_count == 1000
    assert default.tick_days == 7

    custom = TerminalSessionData(
        name="  scalp  ",
        venue=Venue.BYBIT,
        account="Main",
        watchlist="crypto",
        iid=make_iid("BYBIT.PERPETUAL.BTCUSDT"),
        tf=TimeFrame.M5,
        bars_count=500,
        tick_days=0,
    )
    assert custom.name == "scalp"

    encoded = msgspec.json.encode(custom)
    decoded = msgspec.json.decode(encoded, type=TerminalSessionData)
    assert decoded == custom


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        ({"name": "   "}, "Session name cannot be empty"),
        ({"name": "dir/name"}, "cannot contain path separators"),
        ({"name": "dir\\name"}, "cannot contain path separators"),
        ({"bars_count": 0}, "Invalid 'bars_count'"),
        ({"tick_days": -1}, "Invalid 'tick_days'"),
    ],
)
def test_validation_errors(kwargs: dict[str, object], match: str) -> None:
    base: dict[str, object] = {
        "name": "main",
        "venue": Venue.BYBIT,
        "account": None,
        "watchlist": None,
        "iid": None,
        "tf": TimeFrame.H1,
        "bars_count": 100,
        "tick_days": 1,
    }
    base.update(kwargs)

    with pytest.raises(ValueError, match=match):
        TerminalSessionData(**base)  # type: ignore[arg-type]
