# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.gateway.bybit.mapper.account import AccountMapper
from avin.gateway.bybit.mapper.instrument import InstrumentMapper
from avin.gateway.bybit.mapper.market import MarketMapper
from avin.gateway.bybit.mapper.order import OrderMapper
from avin.gateway.bybit.mapper.time import TimeMapper


class Mapper(
    TimeMapper,
    InstrumentMapper,
    MarketMapper,
    OrderMapper,
    AccountMapper,
):
    pass
