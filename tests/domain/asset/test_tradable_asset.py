# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.asset.perpetual import Perpetual
from avin.domain.asset.tradable_asset import TradableAsset
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from tests._factories.instrument import make_perp_info


def test_tradable_asset_cannot_be_instantiated() -> None:
    with pytest.raises(TypeError):
        TradableAsset(make_perp_info())  # type: ignore[abstract]


def test_tradable_asset_rounding() -> None:
    asset = Perpetual(
        make_perp_info("BTCUSDT", price_step=0.1, quantity_step=0.001)
    )

    assert isinstance(asset, TradableAsset)
    assert asset.round_price(Price(105000.16)) == Price(105000.2)
    assert asset.round_quantity(Quantity(0.1239)) == Quantity(0.123)
