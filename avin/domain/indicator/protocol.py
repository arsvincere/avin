# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import Protocol

from avin.core.id import Id
from avin.domain.indicator.meta import AssetIndicatorMeta, ChartIndicatorMeta


class ChartIndicator(Protocol):
    @property
    def id(self) -> Id: ...

    @property
    def name(self) -> str: ...

    @property
    def meta(self) -> ChartIndicatorMeta: ...

    def __eq__(self, other: object) -> bool: ...

    def __hash__(self) -> int: ...


class AssetIndicator(Protocol):
    @property
    def id(self) -> Id: ...

    @property
    def name(self) -> str: ...

    @property
    def meta(self) -> AssetIndicatorMeta: ...

    def __eq__(self, other: object) -> bool: ...

    def __hash__(self) -> int: ...
