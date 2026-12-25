# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Callable

from avin.domain.asset.any import AnyAsset
from avin.domain.instrument.instrument_id import InstrumentId
from avin.runtime.state.asset import AssetState
from avin.runtime.state.indicator import IndicatorState
from avin.runtime.state.venue import VenueState

type AssetEvictCallback = Callable[[InstrumentId, AnyAsset], None]


class State:
    def __init__(
        self,
        *,
        max_assets: int | None = None,
    ) -> None:
        self._asset_state = AssetState(max_assets=max_assets)
        self._indicator_state = IndicatorState()
        self._venue_state = VenueState()

    @property
    def venue(self) -> VenueState:
        return self._venue_state

    @property
    def asset(self) -> AssetState:
        return self._asset_state

    @property
    def indicator(self) -> IndicatorState:
        return self._indicator_state

    def clear(self) -> None:
        self._venue_state.clear()
        self._indicator_state.clear()
        self._asset_state.clear()
