# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from avin.domain.asset.any import AnyAsset
    from avin.domain.chart.chart import Chart
    from avin.domain.indicator.protocol import AssetIndicator, ChartIndicator


class ChartIndicatorFactory(Protocol):
    def create(self, chart: Chart) -> ChartIndicator: ...


class AssetIndicatorFactory(Protocol):
    def create(self, asset: AnyAsset) -> AssetIndicator: ...


type IndicatorFactory = ChartIndicatorFactory | AssetIndicatorFactory
