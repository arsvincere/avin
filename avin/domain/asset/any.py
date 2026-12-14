# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.asset.perpetual import Perpetual
from avin.domain.asset.spot import Spot

type AnyAsset = Spot | Perpetual
