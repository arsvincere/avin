# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.market.side import Side


def test_side_values_str_and_opposite() -> None:
    assert Side.BUY == 1
    assert Side.SELL == -1
    assert str(Side.BUY) == "Buy"
    assert str(Side.SELL) == "Sell"
    assert Side.BUY.opposite is Side.SELL
    assert Side.SELL.opposite is Side.BUY


def test_side_key_and_from_key() -> None:
    assert Side.BUY.key() == "buy"
    assert Side.SELL.key() == "sell"

    assert Side.from_key("buy") is Side.BUY
    assert Side.from_key("  SELL  ") is Side.SELL
    assert Side.from_key("Buy") is Side.BUY

    with pytest.raises(ValueError, match="Unknown side"):
        Side.from_key("unknown")
