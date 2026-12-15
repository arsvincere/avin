# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.asset.base_asset import BaseAsset
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity


class TradableAsset(BaseAsset):
    def round_price(self, price: Price) -> Price:
        return self._info.round_price(price)

    def round_quantity(self, quantity: Quantity) -> Quantity:
        return self._info.round_qty(quantity)
