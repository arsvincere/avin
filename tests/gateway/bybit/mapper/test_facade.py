# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.instrument.category import Category
from avin.domain.market.side import Side
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.bybit.mapper.facade import Mapper


def test_mapper_facade_exposes_all_submappers() -> None:
    assert Mapper.to_bybit_tf(TimeFrame.H1) == "60"
    assert Mapper.to_bybit_category(Category.SPOT) == "spot"
    assert Mapper.to_bybit_side(Side.BUY) == "Buy"
    assert hasattr(Mapper, "to_bybit_post_payload")
    assert hasattr(Mapper, "from_bybit_balances")
