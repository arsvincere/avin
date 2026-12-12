# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker


def test_creation_and_str() -> None:
    iid = InstrumentId(
        exchange=Exchange.MOEX,
        category=Category.SHARE,
        ticker=Ticker("SBER"),
    )
    assert iid.exchange is Exchange.MOEX
    assert iid.category is Category.SHARE
    assert iid.ticker == Ticker("SBER")
    assert str(iid) == "MOEX.SHARE.SBER"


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
    original = InstrumentId(exchange, category, ticker)
    as_str = str(original)

    assert as_str == expected_str
    assert InstrumentId.parse(as_str) == original


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            "MOEX.SHARE.SBER",
            InstrumentId(Exchange.MOEX, Category.SHARE, Ticker("SBER")),
        ),
        (
            "moex.share.sber",
            InstrumentId(Exchange.MOEX, Category.SHARE, Ticker("SBER")),
        ),
        (
            "  Bybit.Perpetual.btcusdt \n",
            InstrumentId(
                Exchange.BYBIT, Category.PERPETUAL, Ticker("BTCUSDT")
            ),
        ),
        (
            "MOEX.FUTURE.Si-12.26",
            InstrumentId(Exchange.MOEX, Category.FUTURE, Ticker("SI-12.26")),
        ),
    ],
)
def test_parse_valid_formats(raw: str, expected: InstrumentId) -> None:
    assert InstrumentId.parse(raw) == expected


def test_equality_hashing_and_immutability() -> None:
    iid1 = InstrumentId(Exchange.MOEX, Category.SHARE, Ticker("SBER"))
    iid2 = InstrumentId.parse("moex.share.sber")
    iid3 = InstrumentId(Exchange.BYBIT, Category.SPOT, Ticker("BTCUSDT"))

    assert iid1 == iid2
    assert iid1 != iid3
    assert hash(iid1) == hash(iid2)
    assert len({iid1, iid2, iid3}) == 2

    with pytest.raises(AttributeError):
        iid1.ticker = Ticker("GAZP")  # type: ignore[misc]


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
        InstrumentId.parse(invalid_str)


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
        InstrumentId.parse(invalid_component_str)
