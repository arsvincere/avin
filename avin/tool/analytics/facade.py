# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.runtime.context import Context
from avin.tool.analytics.bar.profiler import BarProfiler


class Analytics:
    _bar: BarProfiler | None = None

    @classmethod
    def bar(cls) -> BarProfiler:
        if cls._bar is None:
            ctx = Context.default()
            cls._bar = BarProfiler(ctx.svc)

        return cls._bar
