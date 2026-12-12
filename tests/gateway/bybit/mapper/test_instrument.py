# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.gateway.bybit.mapper.instrument import InstrumentMapper


def test_category_roundtrip_and_errors() -> None:
    assert InstrumentMapper.to_bybit_category(Category.SPOT) == "spot"
    assert InstrumentMapper.to_bybit_category(Category.PERPETUAL) == "linear"
    assert InstrumentMapper.from_bybit_category("spot") is Category.SPOT
    assert (
        InstrumentMapper.from_bybit_category("linear") is Category.PERPETUAL
    )

    with pytest.raises(ValueError, match="Unsupported Bybit category"):
        InstrumentMapper.to_bybit_category(Category.SHARE)

    with pytest.raises(ValueError, match="Unknown Bybit category"):
        InstrumentMapper.from_bybit_category("inverse")


def test_from_bybit_spot_filters_non_trading() -> None:
    raw = [
        {
            "symbol": "BTCUSDT",
            "quoteCoin": "USDT",
            "status": "Trading",
            "priceFilter": {"tickSize": "0.01"},
            "lotSizeFilter": {"basePrecision": "0.00001"},
        },
        {
            "symbol": "OLDUSDT",
            "quoteCoin": "USDT",
            "status": "Closed",
            "priceFilter": {"tickSize": "0.01"},
            "lotSizeFilter": {"basePrecision": "0.1"},
        },
    ]

    items = InstrumentMapper.from_bybit_spot(raw)
    assert len(items) == 1
    info = items[0]
    assert info.provider is Provider.BYBIT
    assert info.iid == InstrumentId(
        Exchange.BYBIT, Category.SPOT, Ticker("BTCUSDT")
    )
    assert info.name == "BTCUSDT"
    assert info.currency == "USDT"
    assert info.price_step == Price(0.01)
    assert info.quantity_step == Quantity(0.00001)
    assert info.raw_info == raw[0]


def test_from_bybit_perp_filters_status_contract_and_symbol_type() -> None:
    raw = [
        {
            "symbol": "ETHUSDT",
            "quoteCoin": "USDT",
            "status": "Trading",
            "contractType": "LinearPerpetual",
            "symbolType": "innovation",
            "priceFilter": {"tickSize": "0.05"},
            "lotSizeFilter": {"qtyStep": "0.01"},
        },
        {
            "symbol": "BTC-27MAR26",
            "quoteCoin": "USDT",
            "status": "Trading",
            "contractType": "LinearFutures",
            "priceFilter": {"tickSize": "0.5"},
            "lotSizeFilter": {"qtyStep": "0.001"},
        },
        {
            "symbol": "AAPLUSDT",
            "quoteCoin": "USDT",
            "status": "Trading",
            "contractType": "LinearPerpetual",
            "symbolType": "stock",
            "priceFilter": {"tickSize": "0.01"},
            "lotSizeFilter": {"qtyStep": "0.1"},
        },
        {
            "symbol": "DEADUSDT",
            "quoteCoin": "USDT",
            "status": "Settling",
            "contractType": "LinearPerpetual",
            "priceFilter": {"tickSize": "0.1"},
            "lotSizeFilter": {"qtyStep": "0.1"},
        },
    ]

    items = InstrumentMapper.from_bybit_perp(raw)
    assert len(items) == 1
    info = items[0]
    assert info.iid == InstrumentId(
        Exchange.BYBIT, Category.PERPETUAL, Ticker("ETHUSDT")
    )
    assert info.price_step == Price(0.05)
    assert info.quantity_step == Quantity(0.01)
