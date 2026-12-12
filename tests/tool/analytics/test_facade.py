# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Iterator

import pytest
from avin.tool.analytics.bar.profiler import BarProfiler
from avin.tool.analytics.facade import Analytics


@pytest.fixture(autouse=True)
def _reset_analytics() -> Iterator[None]:
    Analytics._bar = None
    yield
    Analytics._bar = None


def test_analytics_facade_lazy_singleton(tmp_workspace: object) -> None:
    p1 = Analytics.bar()
    p2 = Analytics.bar()

    assert isinstance(p1, BarProfiler)
    assert p1 is p2
