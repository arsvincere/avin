# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.instrument.ticker import Ticker


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("SBER", "SBER"),
        ("sber", "SBER"),
        ("  btcusdt\n\t ", "BTCUSDT"),
        ("Si-12.26", "SI-12.26"),
        ("BTC-27MAR26-100000-C", "BTC-27MAR26-100000-C"),
        ("1000PEPEUSDT", "1000PEPEUSDT"),
        ("IMOEX_2", "IMOEX_2"),
    ],
)
def test_normalization_and_str(raw: str, expected: str) -> None:
    ticker = Ticker(raw)
    assert ticker.value == expected
    assert str(ticker) == expected


def test_key_and_roundtrip() -> None:
    ticker = Ticker("Si-12.26")
    assert ticker.key() == "si-12.26"
    assert Ticker.from_key(ticker.key()) == ticker


def test_equality_and_hashing() -> None:
    t1 = Ticker("sber")
    t2 = Ticker("  SBER ")
    t3 = Ticker("GAZP")

    assert t1 == t2
    assert t1 != t3
    assert hash(t1) == hash(t2)
    assert len({t1, t2, t3}) == 2


def test_immutability() -> None:
    ticker = Ticker("SBER")
    with pytest.raises(AttributeError):
        ticker.value = "GAZP"  # type: ignore[misc]


@pytest.mark.parametrize("empty_value", ["", "   ", "\n\t"])
def test_empty_ticker_raises_value_error(empty_value: str) -> None:
    with pytest.raises(ValueError, match="Ticker cannot be empty"):
        Ticker(empty_value)


@pytest.mark.parametrize(
    "invalid_ticker",
    [
        "SBER GAZP",
        "BTC/USDT",
        "SBER@MOEX",
        "-SBER",
        ".SBER",
        "_SBER",
        "СБЕР",
    ],
)
def test_invalid_characters_raise_value_error(invalid_ticker: str) -> None:
    with pytest.raises(ValueError, match="Invalid ticker"):
        Ticker(invalid_ticker)
