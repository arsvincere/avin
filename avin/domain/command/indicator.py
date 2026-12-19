# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.indicator.meta import IndicatorMeta


class AddIndicator(msgspec.Struct, frozen=True):
    meta: IndicatorMeta


class RemoveIndicator(msgspec.Struct, frozen=True):
    meta: IndicatorMeta


class ClearIndicators(msgspec.Struct, frozen=True):
    pass


type IndicatorCommand = AddIndicator | RemoveIndicator | ClearIndicators
