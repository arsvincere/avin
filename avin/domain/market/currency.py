# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import enum


class Currency(enum.StrEnum):
    USDT = "USDT"
    USDC = "USDC"
    USDE = "USDE"
    BTC = "BTC"
    ETH = "ETH"
    SOL = "SOL"

    RUB = "RUB"
    USD = "USD"
    EUR = "EUR"
    CNY = "CNY"

    @classmethod
    def from_str(cls, val: str) -> Currency | None:
        try:
            return cls(val)
        except ValueError:
            return None
