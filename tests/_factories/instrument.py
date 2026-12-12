# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import Any

from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.instrument.watchlist import Watchlist
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity


def make_iid(raw: str = "BYBIT.PERPETUAL.BTCUSDT") -> InstrumentId:
    return InstrumentId.parse(raw)


def make_perp_info(
    ticker: str = "BTCUSDT",
    *,
    name: str | None = None,
    currency: str = "USDT",
    price_step: float = 0.1,
    quantity_step: float = 0.001,
    raw_info: dict[str, Any] | None = None,
) -> InstrumentInfo:
    iid = make_iid(f"BYBIT.PERPETUAL.{ticker}")
    return InstrumentInfo(
        provider=Provider.BYBIT,
        iid=iid,
        name=name or f"{ticker} Perpetual",
        currency=currency,
        price_step=Price(price_step),
        quantity_step=Quantity(quantity_step),
        raw_info=raw_info if raw_info is not None else {"symbol": ticker},
    )


def make_spot_info(
    ticker: str = "BTCUSDT",
    *,
    name: str | None = None,
    currency: str = "USDT",
    price_step: float = 0.01,
    quantity_step: float = 0.00001,
    raw_info: dict[str, Any] | None = None,
) -> InstrumentInfo:
    iid = make_iid(f"BYBIT.SPOT.{ticker}")
    return InstrumentInfo(
        provider=Provider.BYBIT,
        iid=iid,
        name=name or f"{ticker} Spot",
        currency=currency,
        price_step=Price(price_step),
        quantity_step=Quantity(quantity_step),
        raw_info=raw_info if raw_info is not None else {"symbol": ticker},
    )


def make_share_info(
    ticker: str = "SBER",
    *,
    name: str = "Сбер Банк",
    currency: str = "RUB",
    price_step: float = 0.01,
    quantity_step: float = 10.0,
    raw_info: dict[str, Any] | None = None,
) -> InstrumentInfo:
    iid = make_iid(f"MOEX.SHARE.{ticker}")
    return InstrumentInfo(
        provider=Provider.TBANK,
        iid=iid,
        name=name,
        currency=currency,
        price_step=Price(price_step),
        quantity_step=Quantity(quantity_step),
        raw_info=raw_info if raw_info is not None else {"ticker": ticker},
    )


def make_watchlist(
    name: str = "default",
    iids: list[InstrumentId] | None = None,
) -> Watchlist:
    items = (
        list(iids)
        if iids is not None
        else [
            make_iid("BYBIT.PERPETUAL.BTCUSDT"),
            make_iid("BYBIT.PERPETUAL.ETHUSDT"),
        ]
    )
    return Watchlist(name, items)
