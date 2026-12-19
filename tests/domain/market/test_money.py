# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec
import pytest
from avin.domain.market.amount import Amount
from avin.domain.market.currency import Currency
from avin.domain.market.money import Money


def test_money_init_and_str() -> None:
    m = Money(Amount(150.5), Currency.USDT)
    assert m.amount == Amount(150.5)
    assert m.currency is Currency.USDT
    assert str(m) == "150.5 USDT"


def test_money_is_zero() -> None:
    assert Money(Amount(0.0), Currency.RUB).is_zero is True
    assert Money(Amount(10.0), Currency.RUB).is_zero is False


def test_money_arithmetic() -> None:
    m1 = Money(Amount(100.0), Currency.USDT)
    m2 = Money(Amount(40.0), Currency.USDT)

    assert m1 + m2 == Money(Amount(140.0), Currency.USDT)
    assert m1 - m2 == Money(Amount(60.0), Currency.USDT)
    assert -m1 == Money(Amount(-100.0), Currency.USDT)


def test_money_currency_mismatch() -> None:
    usdt = Money(Amount(100.0), Currency.USDT)
    rub = Money(Amount(100.0), Currency.RUB)

    with pytest.raises(ValueError, match="Currency mismatch"):
        _ = usdt + rub

    with pytest.raises(ValueError, match="Currency mismatch"):
        _ = usdt - rub


def test_money_msgspec_roundtrip() -> None:
    original = Money(Amount(250.0), Currency.BTC)
    encoded = msgspec.json.encode(original)
    decoded = msgspec.json.decode(encoded, type=Money)
    assert decoded == original
