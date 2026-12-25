# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import Symbol
from avin.domain.instrument.ticker import Ticker


def test_creation_and_str() -> None:
    symbol = Symbol(
        exchange=Exchange.MOEX,
        category=Category.SHARE,
        ticker=Ticker("SBER"),
    )
    assert symbol.exchange is Exchange.MOEX
    assert symbol.category is Category.SHARE
    assert symbol.ticker == Ticker("SBER")
    assert str(symbol) == "MOEX.SHARE.SBER"


@pytest.mark.parametrize(
    ("exchange", "category", "ticker", "expected_str"),
    [
        (
            Exchange.MOEX,
            Category.SHARE,
            Ticker("SBER"),
            "MOEX.SHARE.SBER",
        ),
        (
            Exchange.MOEX,
            Category.FUTURE,
            Ticker("Si-12.26"),
            "MOEX.FUTURE.SI-12.26",
        ),
        (
            Exchange.BYBIT,
            Category.SPOT,
            Ticker("BTCUSDT"),
            "BYBIT.SPOT.BTCUSDT",
        ),
        (
            Exchange.BYBIT,
            Category.PERPETUAL,
            Ticker("ETHUSDT"),
            "BYBIT.PERPETUAL.ETHUSDT",
        ),
        (
            Exchange.BYBIT,
            Category.OPTION,
            Ticker("BTC-27MAR26-100000-C"),
            "BYBIT.OPTION.BTC-27MAR26-100000-C",
        ),
    ],
)
def test_roundtrip_str_and_parse(
    exchange: Exchange,
    category: Category,
    ticker: Ticker,
    expected_str: str,
) -> None:
    original = Symbol(exchange, category, ticker)
    as_str = str(original)

    assert as_str == expected_str
    assert Symbol.parse(as_str) == original


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            "MOEX.SHARE.SBER",
            Symbol(Exchange.MOEX, Category.SHARE, Ticker("SBER")),
        ),
        (
            "moex.share.sber",
            Symbol(Exchange.MOEX, Category.SHARE, Ticker("SBER")),
        ),
        (
            "  Bybit.Perpetual.btcusdt \n",
            Symbol(Exchange.BYBIT, Category.PERPETUAL, Ticker("BTCUSDT")),
        ),
        (
            "MOEX.FUTURE.Si-12.26",
            Symbol(Exchange.MOEX, Category.FUTURE, Ticker("SI-12.26")),
        ),
    ],
)
def test_parse_valid_formats(raw: str, expected: Symbol) -> None:
    assert Symbol.parse(raw) == expected


def test_equality_hashing_and_immutability() -> None:
    symbol1 = Symbol(Exchange.MOEX, Category.SHARE, Ticker("SBER"))
    symbol2 = Symbol.parse("moex.share.sber")
    symbol3 = Symbol(Exchange.BYBIT, Category.SPOT, Ticker("BTCUSDT"))

    assert symbol1 == symbol2
    assert symbol1 != symbol3
    assert hash(symbol1) == hash(symbol2)
    assert len({symbol1, symbol2, symbol3}) == 2

    with pytest.raises(AttributeError):
        symbol1.ticker = Ticker("GAZP")  # type: ignore[misc]


@pytest.mark.parametrize(
    "invalid_str",
    [
        "",
        "   ",
        "MOEX",
        "MOEX.SHARE",
        "MOEX/SHARE/SBER",
        "MOEX-SHARE-SBER",
    ],
)
def test_parse_invalid_structure_raises_value_error(invalid_str: str) -> None:
    with pytest.raises(ValueError, match="Invalid InstrumentId"):
        Symbol.parse(invalid_str)


@pytest.mark.parametrize(
    "invalid_component_str",
    [
        "UNKNOWN.SHARE.SBER",
        "MOEX.UNKNOWN.SBER",
        "MOEX.SHARE.",
        "MOEX.SHARE.SBER GAZP",
    ],
)
def test_parse_invalid_components_raise_value_error(
    invalid_component_str: str,
) -> None:
    with pytest.raises(ValueError):
        Symbol.parse(invalid_component_str)
