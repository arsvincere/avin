# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec
import pytest
from avin.domain.order.order_kind import OrderKind


def test_values_and_str() -> None:
    assert OrderKind.MARKET == "Market"
    assert OrderKind.LIMIT == "Limit"
    assert OrderKind.STOP == "Stop"
    assert OrderKind.STOP_LIMIT == "StopLimit"

    assert str(OrderKind.MARKET) == "Market"
    assert str(OrderKind.STOP_LIMIT) == "StopLimit"


@pytest.mark.parametrize("member", list(OrderKind))
def test_msgspec_roundtrip(member: OrderKind) -> None:
    encoded = msgspec.json.encode(member)
    decoded = msgspec.json.decode(encoded, type=OrderKind)
    assert decoded is member
