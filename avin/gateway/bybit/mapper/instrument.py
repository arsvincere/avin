# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import Any

from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity


class InstrumentMapper:
    @staticmethod
    def to_bybit_category(category: Category) -> str:
        bybit_cat = _TO_BYBIT_CATEGORY.get(category)
        if bybit_cat is None:
            raise ValueError(f"Unsupported Bybit category: {category}")

        return bybit_cat

    @staticmethod
    def from_bybit_category(raw_category: str) -> Category:
        cat = _FROM_BYBIT_CATEGORY.get(raw_category)
        if cat is None:
            raise ValueError(f"Unknown Bybit category: {raw_category}")

        return cat

    @staticmethod
    def from_bybit_spot(
        raw_spots: list[dict[str, Any]],
    ) -> list[InstrumentInfo]:
        result: list[InstrumentInfo] = []

        for item in raw_spots:
            if item.get("status") != "Trading":
                continue

            ticker = Ticker(item["symbol"])
            name = item["symbol"]
            currency = item["quoteCoin"]
            price_step = Price(float(item["priceFilter"]["tickSize"]))
            quantity_step = Quantity(
                float(item["lotSizeFilter"]["basePrecision"])
            )

            info = InstrumentInfo(
                provider=Provider.BYBIT,
                iid=InstrumentId(Exchange.BYBIT, Category.SPOT, ticker),
                name=name,
                currency=currency,
                price_step=price_step,
                quantity_step=quantity_step,
                raw_info=item,
            )
            result.append(info)

        return result

    @staticmethod
    def from_bybit_perp(
        raw_perps: list[dict[str, Any]],
    ) -> list[InstrumentInfo]:
        result: list[InstrumentInfo] = []

        for item in raw_perps:
            if item.get("status") != "Trading":
                continue
            if item.get("contractType") != "LinearPerpetual":
                continue
            if item.get("symbolType") in _EXCLUDED_SYMBOL_TYPES:
                continue

            ticker = Ticker(item["symbol"])
            name = item["symbol"]
            currency = item["quoteCoin"]
            price_step = Price(float(item["priceFilter"]["tickSize"]))
            quantity_step = Quantity(float(item["lotSizeFilter"]["qtyStep"]))

            info = InstrumentInfo(
                provider=Provider.BYBIT,
                iid=InstrumentId(Exchange.BYBIT, Category.PERPETUAL, ticker),
                name=name,
                currency=currency,
                price_step=price_step,
                quantity_step=quantity_step,
                raw_info=item,
            )
            result.append(info)

        return result


_TO_BYBIT_CATEGORY: dict[Category, str] = {
    Category.SPOT: "spot",
    Category.PERPETUAL: "linear",
}

_FROM_BYBIT_CATEGORY: dict[str, Category] = {
    "spot": Category.SPOT,
    "linear": Category.PERPETUAL,
}

_EXCLUDED_SYMBOL_TYPES = ("stock", "commodity", "forex", "ETF")
