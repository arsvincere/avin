# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.asset.base_asset import BaseAsset
from avin.domain.asset.perpetual import Perpetual
from avin.domain.asset.tradable_asset import TradableAsset
from tests._factories.instrument import make_perp_info, make_spot_info


def test_perpetual_creation_and_category_validation() -> None:
    perp = Perpetual(make_perp_info("BTCUSDT"))

    assert isinstance(perp, TradableAsset)
    assert isinstance(perp, BaseAsset)
    assert str(perp) == "BYBIT.PERPETUAL.BTCUSDT"

    with pytest.raises(ValueError, match="Expected category Perpetual"):
        Perpetual(make_spot_info("BTCUSDT"))
