# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec
import pytest
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from tests._factories.instrument import (
    make_iid,
    make_perp_info,
    make_share_info,
)


def test_creation_and_properties() -> None:
    info = make_perp_info(
        "BTCUSDT",
        name="Bitcoin",
        raw_info={"symbol": "BTCUSDT", "symbolId": 5},
    )

    assert info.provider is Provider.BYBIT
    assert info.iid == make_iid("BYBIT.PERPETUAL.BTCUSDT")
    assert info.exchange is Exchange.BYBIT
    assert info.category is Category.PERPETUAL
    assert info.ticker == Ticker("BTCUSDT")
    assert info.name == "Bitcoin"
    assert info.currency == "USDT"
    assert info.price_step == Price(0.1)
    assert info.quantity_step == Quantity(0.001)
    assert info.raw_info == {"symbol": "BTCUSDT", "symbolId": 5}
    assert str(info) == "BYBIT.PERPETUAL.BTCUSDT"


def test_default_raw_info_and_immutability() -> None:
    info = InstrumentInfo(
        provider=Provider.BYBIT,
        iid=make_iid("BYBIT.PERPETUAL.ETHUSDT"),
        name="Ethereum",
        currency="USDT",
        price_step=Price(0.01),
        quantity_step=Quantity(0.01),
    )

    assert info.raw_info == {}

    with pytest.raises(AttributeError):
        info.name = "ETH"  # type: ignore[misc]


@pytest.mark.parametrize(
    ("raw_price", "expected_price"),
    [
        (95000.14, 95000.1),
        (95000.15, 95000.2),
        (95000.0, 95000.0),
    ],
)
def test_round_price_bybit(raw_price: float, expected_price: float) -> None:
    btc = make_perp_info()
    assert btc.round_price(Price(raw_price)) == Price(expected_price)


def test_round_price_avoids_float_artifacts() -> None:
    sber = make_share_info()
    rounded = sber.round_price(Price(0.034))
    assert rounded == Price(0.03)
    assert str(rounded) == "0.03"


@pytest.mark.parametrize(
    ("raw_qty", "expected_qty"),
    [
        (0.0019, 0.001),
        (0.002, 0.002),
        (0.0009, 0.0),
    ],
)
def test_round_quantity_bybit(raw_qty: float, expected_qty: float) -> None:
    btc = make_perp_info()
    assert btc.round_quantity(Quantity(raw_qty)) == Quantity(expected_qty)


@pytest.mark.parametrize(
    ("raw_qty", "expected_qty"),
    [
        (29.0, 20.0),
        (10.0, 10.0),
        (9.0, 0.0),
    ],
)
def test_round_quantity_moex_lot(raw_qty: float, expected_qty: float) -> None:
    sber = make_share_info()
    assert sber.round_quantity(Quantity(raw_qty)) == Quantity(expected_qty)


def test_msgspec_json_roundtrip() -> None:
    original = make_share_info(
        raw_info={"figi": "BBG004730N88", "lot": 10},
    )
    encoded = msgspec.json.encode(original)
    decoded = msgspec.json.decode(encoded, type=InstrumentInfo)

    assert decoded == original
    assert decoded.raw_info == {"figi": "BBG004730N88", "lot": 10}


@pytest.mark.parametrize(
    ("kwargs_override", "match_msg"),
    [
        ({"name": ""}, "name cannot be empty"),
        ({"name": "   "}, "name cannot be empty"),
        ({"currency": ""}, "currency cannot be empty"),
        ({"price_step": Price(0.0)}, "'price_step' must be > 0"),
        ({"price_step": Price(-0.1)}, "'price_step' must be > 0"),
        ({"quantity_step": Quantity(0.0)}, "'quantity_step' must be > 0"),
    ],
)
def test_validation_errors(
    kwargs_override: dict[str, object],
    match_msg: str,
) -> None:
    base: dict[str, object] = {
        "provider": Provider.BYBIT,
        "iid": make_iid("BYBIT.PERPETUAL.BTCUSDT"),
        "name": "Bitcoin",
        "currency": "USDT",
        "price_step": Price(0.1),
        "quantity_step": Quantity(0.001),
        "raw_info": {},
    }
    base.update(kwargs_override)

    with pytest.raises(ValueError, match=match_msg):
        InstrumentInfo(**base)  # type: ignore[arg-type]
