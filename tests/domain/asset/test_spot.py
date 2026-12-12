# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.asset.base_asset import BaseAsset
from avin.domain.asset.spot import Spot
from avin.domain.asset.tradable_asset import TradableAsset
from tests._factories.instrument import make_perp_info, make_spot_info


def test_spot_creation_and_category_validation() -> None:
    spot = Spot(make_spot_info("BTCUSDT"))

    assert isinstance(spot, TradableAsset)
    assert isinstance(spot, BaseAsset)
    assert str(spot) == "BYBIT.SPOT.BTCUSDT"

    with pytest.raises(ValueError, match="Expected category Spot"):
        Spot(make_perp_info("BTCUSDT"))
