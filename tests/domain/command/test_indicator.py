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
from avin.domain.command.indicator import (
    AddIndicator,
    ClearIndicators,
    RemoveIndicator,
)
from avin.domain.indicator.kind import IndicatorKind
from avin.domain.indicator.protocol import ChartIndicator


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


def test_indicator_commands_creation_and_immutability() -> None:
    meta = _FakeChartMeta()
    cmd_add = AddIndicator(meta=meta)  # type: ignore
    cmd_rem = RemoveIndicator(meta=meta)  # type: ignore
    cmd_clr = ClearIndicators()

    assert cmd_add.meta is meta
    assert cmd_rem.meta is meta
    assert isinstance(cmd_clr, ClearIndicators)

    with pytest.raises(AttributeError):
        cmd_add.meta = meta  # type: ignore[misc]
