# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec
import pytest
from avin.domain.footprint.tick import Tick
from avin.domain.market.side import Side
from tests._factories.market import make_tick
from tests._factories.time import make_time


def test_tick_creation_str_and_properties() -> None:
    t = make_time("2026-01-01 12:30:45")
    tick = Tick(time=t, side=Side.BUY, price=50000.0, qty=0.5, amount=25000.0)

    assert tick.time == t
    assert tick.dt == t.dt()
    assert tick.side is Side.BUY
    assert tick.price == 50000.0
    assert tick.qty == 0.5
    assert tick.amount == 25000.0
    assert str(tick) == "Tick 2026-01-01 12:30:45 Buy 50000.0 * 0.5 = 25000.0"


def test_tick_is_buy_and_is_sell() -> None:
    buy_tick = make_tick(side=Side.BUY)
    sell_tick = make_tick(side=Side.SELL)

    assert buy_tick.is_buy() is True
    assert buy_tick.is_sell() is False

    assert sell_tick.is_buy() is False
    assert sell_tick.is_sell() is True


def test_tick_immutability_and_msgspec_roundtrip() -> None:
    tick = make_tick("2026-01-01 10:00", side=Side.SELL, price=100.0, qty=2.0)

    with pytest.raises(AttributeError):
        tick.price = 101.0  # type: ignore[misc]

    encoded = msgspec.json.encode(tick)
    decoded = msgspec.json.decode(encoded, type=Tick)
    assert decoded == tick
