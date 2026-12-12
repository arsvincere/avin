# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec
import pytest
from avin.domain.order.time_in_force import TimeInForce


def test_values_and_str() -> None:
    assert TimeInForce.GTC == "gtc"
    assert TimeInForce.IOC == "ioc"
    assert TimeInForce.FOK == "fok"
    assert TimeInForce.POST_ONLY == "post_only"
    assert TimeInForce.DAY == "day"

    assert str(TimeInForce.GTC) == "gtc"
    assert str(TimeInForce.POST_ONLY) == "post_only"


@pytest.mark.parametrize("member", list(TimeInForce))
def test_msgspec_roundtrip(member: TimeInForce) -> None:
    encoded = msgspec.json.encode(member)
    decoded = msgspec.json.decode(encoded, type=TimeInForce)
    assert decoded is member
