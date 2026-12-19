# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import click
import pytest
from avin.app.cli.types import (
    CATEGORY,
    EXCHANGE,
    INSTRUMENT_ID,
    MARKET_DATA,
    PROVIDER,
    YEAR,
)
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.year import Year


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("bybit", Provider.BYBIT),
        ("BYBIT", Provider.BYBIT),
        ("tbank", Provider.TBANK),
        ("moexalgo", Provider.MOEXALGO),
        (Provider.BYBIT, Provider.BYBIT),
    ],
)
def test_provider_choice_valid(raw: object, expected: Provider) -> None:
    assert PROVIDER.convert(raw, None, None) is expected


def test_provider_choice_invalid() -> None:
    with pytest.raises(click.BadParameter):
        PROVIDER.convert("binance", None, None)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("bybit", Exchange.BYBIT),
        ("MOEX", Exchange.MOEX),
        (Exchange.MOEX, Exchange.MOEX),
    ],
)
def test_exchange_choice_valid(raw: object, expected: Exchange) -> None:
    assert EXCHANGE.convert(raw, None, None) is expected


def test_exchange_choice_invalid() -> None:
    with pytest.raises(click.BadParameter):
        EXCHANGE.convert("nyse", None, None)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("spot", Category.SPOT),
        ("PERPETUAL", Category.PERPETUAL),
        ("share", Category.SHARE),
        (Category.FUTURE, Category.FUTURE),
    ],
)
def test_category_choice_valid(raw: object, expected: Category) -> None:
    assert CATEGORY.convert(raw, None, None) is expected


def test_category_choice_invalid() -> None:
    with pytest.raises(click.BadParameter):
        CATEGORY.convert("unknown", None, None)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            "bybit.perpetual.btcusdt",
            InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT"),
        ),
        (
            "MOEX.SHARE.SBER",
            InstrumentId.parse("MOEX.SHARE.SBER"),
        ),
        (
            InstrumentId.parse("BYBIT.SPOT.ETHUSDT"),
            InstrumentId.parse("BYBIT.SPOT.ETHUSDT"),
        ),
    ],
)
def test_instrument_id_type_valid(
    raw: object, expected: InstrumentId
) -> None:
    assert INSTRUMENT_ID.convert(raw, None, None) == expected


@pytest.mark.parametrize("bad_value", ["invalid", "bybit.btcusdt", ""])
def test_instrument_id_type_invalid(bad_value: str) -> None:
    with pytest.raises(click.BadParameter):
        INSTRUMENT_ID.convert(bad_value, None, None)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("bar_1m", MarketData.BAR_1M),
        ("BAR_1H", MarketData.BAR_1H),
        ("tick", MarketData.TICK),
        (MarketData.BAR_DAY, MarketData.BAR_DAY),
    ],
)
def test_market_data_choice_valid(raw: object, expected: MarketData) -> None:
    assert MARKET_DATA.convert(raw, None, None) is expected


def test_market_data_choice_invalid() -> None:
    with pytest.raises(click.BadParameter):
        MARKET_DATA.convert("bar_2m", None, None)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2025", Year(2025)),
        (2024, Year(2024)),
        (Year(2023), Year(2023)),
    ],
)
def test_year_type_valid(raw: object, expected: Year) -> None:
    assert YEAR.convert(raw, None, None) == expected


@pytest.mark.parametrize("bad_value", ["invalid", "1800", ""])
def test_year_type_invalid(bad_value: str) -> None:
    with pytest.raises(click.BadParameter):
        YEAR.convert(bad_value, None, None)
