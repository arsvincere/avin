# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Literal, Protocol

from avin.domain.indicator.factory import (
    AssetIndicatorFactory,
    ChartIndicatorFactory,
)
from avin.domain.indicator.kind import IndicatorKind


class ChartIndicatorMeta(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def kind(self) -> Literal[IndicatorKind.CHART]: ...

    @property
    def factory(self) -> ChartIndicatorFactory: ...

    def __eq__(self, other: object) -> bool: ...

    def __hash__(self) -> int: ...


class AssetIndicatorMeta(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def kind(self) -> Literal[IndicatorKind.ASSET]: ...

    @property
    def factory(self) -> AssetIndicatorFactory: ...

    def __eq__(self, other: object) -> bool: ...

    def __hash__(self) -> int: ...


type IndicatorMeta = ChartIndicatorMeta | AssetIndicatorMeta
