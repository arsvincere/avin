# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import Literal

import pytest
from avin.domain.chart.chart import Chart
from avin.domain.event.indicator import IndicatorAdded, IndicatorRemoved
from avin.domain.id import Id
from avin.domain.indicator.kind import IndicatorKind
from avin.domain.indicator.protocol import ChartIndicator


class _FakeChartIndicator:
    def __init__(self, meta: _FakeChartMeta) -> None:
        self._id = Id.new()
        self._meta = meta

    @property
    def id(self) -> Id:
        return self._id

    @property
    def name(self) -> str:
        return "Fake"

    @property
    def meta(self) -> _FakeChartMeta:
        return self._meta


class _FakeChartFactory:
    def create(self, chart: Chart) -> ChartIndicator:
        raise NotImplementedError


class _FakeChartMeta:
    @property
    def name(self) -> str:
        return "Fake"

    @property
    def kind(self) -> Literal[IndicatorKind.CHART]:
        return IndicatorKind.CHART

    @property
    def factory(self) -> _FakeChartFactory:
        return _FakeChartFactory()


def test_indicator_events_creation_and_immutability() -> None:
    meta = _FakeChartMeta()
    ev_added = IndicatorAdded(meta=meta)  # type: ignore
    ev_removed = IndicatorRemoved(meta=meta)  # type: ignore

    assert ev_added.meta is meta
    assert ev_removed.meta is meta

    with pytest.raises(AttributeError):
        ev_added.meta = meta  # type: ignore[misc]
