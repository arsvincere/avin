# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.feature.kind import IndicatorKind
from avin.domain.feature.meta import FeatureMeta
from avin.feature.waves.waves import WavesMeta


class IndicatorCatalog:
    @staticmethod
    def all() -> tuple[FeatureMeta, ...]:
        return _ITEMS

    @staticmethod
    def by_kind(kind: IndicatorKind) -> tuple[FeatureMeta, ...]:
        return tuple(item for item in _ITEMS if item.kind is kind)

    @staticmethod
    def get(name: str) -> FeatureMeta:
        for item in _ITEMS:
            if item.name == name:
                return item

        raise ValueError(f"Unknown indicator '{name}'")


_ITEMS: tuple[FeatureMeta, ...] = (WavesMeta(),)
