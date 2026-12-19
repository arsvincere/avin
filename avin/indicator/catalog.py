# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.indicator.kind import IndicatorKind
from avin.domain.indicator.meta import IndicatorMeta
from avin.indicator.waves.waves import WavesMeta


class IndicatorCatalog:
    @staticmethod
    def all() -> tuple[IndicatorMeta, ...]:
        return _ITEMS

    @staticmethod
    def by_kind(kind: IndicatorKind) -> tuple[IndicatorMeta, ...]:
        return tuple(item for item in _ITEMS if item.kind is kind)

    @staticmethod
    def get(name: str) -> IndicatorMeta:
        for item in _ITEMS:
            if item.name == name:
                return item

        raise ValueError(f"Unknown indicator '{name}'")


_ITEMS: tuple[IndicatorMeta, ...] = (WavesMeta(),)
