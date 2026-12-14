# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.asset.loader import Loader
from avin.domain.asset.tradable_asset import TradableAsset
from avin.domain.instrument.category import Category
from avin.domain.instrument.instrument_info import InstrumentInfo


class Perpetual(TradableAsset):
    def __init__(
        self,
        info: InstrumentInfo,
        loader: Loader | None = None,
    ) -> None:
        super().__init__(info, loader)

        if self.category is not Category.PERPETUAL:
            raise ValueError(
                f"Expected category {Category.PERPETUAL}, got {self.category}"
            )
