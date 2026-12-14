# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Any

from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import Symbol
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.instrument.watchlist import Watchlist
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity


def make_symbol(raw: str = "BYBIT.PERPETUAL.BTCUSDT") -> Symbol:
    return Symbol.parse(raw)


def make_perp_info(
    ticker: str = "BTCUSDT",
    *,
    name: str | None = None,
    currency: str = "USDT",
    price_step: float = 0.1,
    qty_step: float = 0.001,
    raw_info: dict[str, Any] | None = None,
) -> InstrumentInfo:
    symbol = make_symbol(f"BYBIT.PERPETUAL.{ticker}")
    return InstrumentInfo(
        provider=Provider.BYBIT,
        symbol=symbol,
        name=name or f"{ticker} Perpetual",
        currency=currency,
        price_step=Price(price_step),
        qty_step=Quantity(qty_step),
        raw_info=raw_info if raw_info is not None else {"symbol": ticker},
    )


def make_spot_info(
    ticker: str = "BTCUSDT",
    *,
    name: str | None = None,
    currency: str = "USDT",
    price_step: float = 0.01,
    qty_step: float = 0.00001,
    raw_info: dict[str, Any] | None = None,
) -> InstrumentInfo:
    symbol = make_symbol(f"BYBIT.SPOT.{ticker}")
    return InstrumentInfo(
        provider=Provider.BYBIT,
        symbol=symbol,
        name=name or f"{ticker} Spot",
        currency=currency,
        price_step=Price(price_step),
        qty_step=Quantity(qty_step),
        raw_info=raw_info if raw_info is not None else {"symbol": ticker},
    )


def make_share_info(
    ticker: str = "SBER",
    *,
    name: str = "Сбер Банк",
    currency: str = "RUB",
    price_step: float = 0.01,
    qty_step: float = 10.0,
    raw_info: dict[str, Any] | None = None,
) -> InstrumentInfo:
    symbol = make_symbol(f"MOEX.SHARE.{ticker}")
    return InstrumentInfo(
        provider=Provider.TBANK,
        symbol=symbol,
        name=name,
        currency=currency,
        price_step=Price(price_step),
        qty_step=Quantity(qty_step),
        raw_info=raw_info if raw_info is not None else {"ticker": ticker},
    )


def make_watchlist(
    name: str = "default",
    symbols: list[Symbol] | None = None,
) -> Watchlist:
    items = (
        list(symbols)
        if symbols is not None
        else [
            make_symbol("BYBIT.PERPETUAL.BTCUSDT"),
            make_symbol("BYBIT.PERPETUAL.ETHUSDT"),
        ]
    )
    return Watchlist(name, items)
