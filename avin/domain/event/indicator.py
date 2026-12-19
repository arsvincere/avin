# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.indicator.meta import IndicatorMeta


class IndicatorAdded(msgspec.Struct, frozen=True):
    meta: IndicatorMeta


class IndicatorRemoved(msgspec.Struct, frozen=True):
    meta: IndicatorMeta


class IndicatorsCleared(msgspec.Struct, frozen=True):
    pass


type IndicatorEvent = IndicatorAdded | IndicatorRemoved | IndicatorsCleared
