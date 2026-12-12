# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.market.currency import Currency


def test_currency_members_and_str() -> None:
    assert len(Currency) == 8
    assert str(Currency.USDT) == "USDT"
    assert str(Currency.USDC) == "USDC"
    assert str(Currency.BTC) == "BTC"
    assert str(Currency.ETH) == "ETH"
    assert str(Currency.RUB) == "RUB"
    assert str(Currency.USD) == "USD"
    assert str(Currency.EUR) == "EUR"
    assert str(Currency.CNY) == "CNY"
    assert Currency("USDT") is Currency.USDT
