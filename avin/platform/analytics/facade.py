# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.platform.analytics.bar.profiler import BarProfiler
from avin.runtime.context import Context
from avin.workspace.root import Workspace


class Analytics:
    _bar: BarProfiler | None = None

    @classmethod
    def bar(cls) -> BarProfiler:
        if cls._bar is None:
            ctx = Context.lab(Workspace.open())
            cls._bar = BarProfiler(ctx.svc)

        return cls._bar
