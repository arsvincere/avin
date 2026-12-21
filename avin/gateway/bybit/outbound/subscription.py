# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘


from avin.domain.command.stream import (
    SubBars,
    SubTicks,
    UnsubBars,
    UnsubTicks,
)
from avin.gateway.bybit.outbound._mapper import OutMapper


class BybitSubscriptionRequest:
    @staticmethod
    def bar(cmd: SubBars | UnsubBars) -> str:
        interval = OutMapper.timeframe(cmd.tf)
        ticker = str(cmd.iid.ticker)

        return f"kline.{interval}.{ticker}"

    @staticmethod
    def tick(cmd: SubTicks | UnsubTicks) -> str:
        ticker = str(cmd.iid.ticker)

        return f"publicTrade.{ticker}"
