# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

"""Bybit V5 REST instruments info schema.

REST Endpoint: GET /v5/market/instruments-info

Raw JSON example (spot):
{
    "category": "spot",                         # product type ("spot")
    "list": [
        {
            "symbolId": 9,                      # internal symbol id
            "symbol": "BTCUSDT",                # symbol name
            "baseCoin": "BTC",                  # base currency
            "quoteCoin": "USDT",                # quote currency
            "innovation": "0",                  # deprecated, use symbolType
            "status": "Trading",                # "Trading", "PreLaunch"...
            "marginTrading": "utaOnly",         # margin support flag
            "stTag": "0",                       # special treatment tag
            "lotSizeFilter": {
                "basePrecision": "0.000001",    # base currency step
                "quotePrecision": "0.0000001",  # quote currency step
                "minOrderQty": "0.000011",      # deprecated min qty
                "maxOrderQty": "83",            # deprecated max qty
                "minOrderAmt": "5",             # min order value
                "maxOrderAmt": "8000000",       # deprecated max value
                "maxLimitOrderQty": "83",       # max limit order size
                "maxMarketOrderQty": "41.5",    # max market order size
                "postOnlyMaxLimitOrderSize": "60000"  # max post-only size
            },
            "priceFilter": {
                "tickSize": "0.1"               # min price step
            },
            "riskParameters": {
                "priceLimitRatioX": "0.005",    # limit price ratio X
                "priceLimitRatioY": "0.01"      # limit price ratio Y
            },
            "symbolType": ""                    # "", "xstocks"...
        }
    ]
}

Raw JSON example (linear):
{
    "category": "linear",                       # product type ("linear")
    "nextPageCursor": "",                       # pagination cursor
    "list": [
        {
            "symbol": "BTCUSDT",                # symbol name
            "symbolId": 5,                      # internal symbol id
            "contractType": "LinearPerpetual",  # contract type
            "status": "Trading",                # "Trading", "Settling"...
            "baseCoin": "BTC",                  # base currency
            "quoteCoin": "USDT",                # quote currency
            "launchTime": "1585526400000",      # launch time (ms as str)
            "deliveryTime": "0",                # delivery time ("0" = perp)
            "deliveryFeeRate": "",              # delivery fee rate
            "priceScale": "2",                  # price decimal scale
            "leverageFilter": {
                "minLeverage": "1",             # min leverage
                "maxLeverage": "100.00",        # max leverage
                "leverageStep": "0.01"          # leverage step
            },
            "priceFilter": {
                "minPrice": "0.10",             # min order price
                "maxPrice": "1999999.80",       # max order price
                "tickSize": "0.10"              # min price step
            },
            "lotSizeFilter": {
                "maxOrderQty": "1190.000",      # max limit order size
                "minOrderQty": "0.001",         # min order size
                "qtyStep": "0.001",             # min size step
                "postOnlyMaxOrderQty": "1190.000",  # deprecated
                "maxMktOrderQty": "500.000",    # max market order size
                "minNotionalValue": "5"         # min order notional value
            },
            "unifiedMarginTrade": true,         # UTA support flag
            "fundingInterval": 480,             # funding interval (min)
            "settleCoin": "USDT",               # settlement currency
            "copyTrading": "both",              # copy trading support
            "upperFundingRate": "0.00375",      # upper funding rate cap
            "lowerFundingRate": "-0.00375",     # lower funding rate cap
            "isPreListing": false,              # pre-market contract flag
            "preListingInfo": null,             # pre-listing auction info
            "riskParameters": {
                "priceLimitRatioX": "0.01",     # limit price ratio X
                "priceLimitRatioY": "0.02"      # limit price ratio Y
            },
            "symbolType": "",                   # "", "stock", "forex"...
            "tags": []                          # symbol tags (e.g. "ST")
        }
    ]
}
"""

from typing import Any

import msgspec

from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.instrument.symbol import Symbol
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.currency import Currency
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity


class BybitPriceFilter(msgspec.Struct, frozen=True):
    # Минимальный шаг цены инструмента
    tick_size: str = msgspec.field(name="tickSize")


class BybitSpotLotFilter(msgspec.Struct, frozen=True):
    # Минимальный шаг объема базовой валюты на споте
    base_precision: str = msgspec.field(name="basePrecision")


class BybitPerpLotFilter(msgspec.Struct, frozen=True):
    # Минимальный шаг объема контракта на фьючерсах
    qty_step: str = msgspec.field(name="qtyStep")


class BybitSpotInfoItem(msgspec.Struct, frozen=True):
    # Тикер инструмента (например, "BTCUSDT")
    symbol: str
    # Валюта котирования ("USDT", "USDC", "BTC"...)
    quote_coin: str = msgspec.field(name="quoteCoin")
    # Статус торгов ("Trading", "PreLaunch", "Delivery"...)
    status: str
    # Фильтр шага цены
    price_filter: BybitPriceFilter = msgspec.field(name="priceFilter")
    # Фильтр шага объема
    lot_size_filter: BybitSpotLotFilter = msgspec.field(name="lotSizeFilter")

    def to_info(self, raw_item: dict[str, Any]) -> InstrumentInfo | None:
        if self.status != "Trading":
            return None

        # скипаем всякую экзотику, расчеты в африканских тугриках и тп.
        currency = Currency.from_str(self.quote_coin)
        if currency is None:
            return None

        symbol = Symbol(Exchange.BYBIT, Category.SPOT, Ticker(self.symbol))

        return InstrumentInfo(
            iid=InstrumentId(Provider.BYBIT, symbol),
            name=self.symbol,
            currency=Currency(self.quote_coin),
            price_step=Price.from_str(self.price_filter.tick_size),
            qty_step=Quantity.from_str(self.lot_size_filter.base_precision),
            raw_info=raw_item,
        )


class BybitPerpInfoItem(msgspec.Struct, frozen=True):
    # Тикер инструмента (например, "BTCUSDT")
    symbol: str
    # Тип контракта ("LinearPerpetual", "LinearFutures", "InversePerpetual")
    contract_type: str = msgspec.field(name="contractType")
    # Статус торгов ("Trading", "Settling", "Closed"...)
    status: str
    # Валюта котирования ("USDT", "USDC")
    quote_coin: str = msgspec.field(name="quoteCoin")
    # Фильтр шага цены
    price_filter: BybitPriceFilter = msgspec.field(name="priceFilter")
    # Фильтр шага объема
    lot_size_filter: BybitPerpLotFilter = msgspec.field(name="lotSizeFilter")
    # Время запуска контракта (Unix timestamp в мс в виде строки)
    launch_time: str = msgspec.field(name="launchTime", default="")
    # Подтип инструмента ("", "stock", "commodity", "forex", "ETF")
    symbol_type: str = msgspec.field(name="symbolType", default="")

    def to_info(self, raw_item: dict[str, Any]) -> InstrumentInfo | None:
        if self.status != "Trading":
            return None
        if self.contract_type != "LinearPerpetual":
            return None
        if self.symbol_type in _EXCLUDED_PERPETUAL_TYPES:
            return None

        # скипаем всякую экзотику, расчеты в африканских тугриках и тп.
        currency = Currency.from_str(self.quote_coin)
        if currency is None:
            return None

        symbol = Symbol(
            Exchange.BYBIT, Category.PERPETUAL, Ticker(self.symbol)
        )

        return InstrumentInfo(
            iid=InstrumentId(Provider.BYBIT, symbol),
            name=self.symbol,
            currency=currency,
            price_step=Price.from_str(self.price_filter.tick_size),
            qty_step=Quantity.from_str(self.lot_size_filter.qty_step),
            raw_info=raw_item,
        )


class BybitHttpInstrumentResponse(msgspec.Struct, frozen=True):
    # Категория инструмента ("spot" или "linear")
    category: str
    # Список словарей инструментов (сохраняется в InstrumentInfo.raw_info)
    items: list[dict[str, Any]] = msgspec.field(name="list")
    # Курсор для пагинации следующей страницы (пустая строка если страниц нет)
    next_page_cursor: str = msgspec.field(name="nextPageCursor", default="")

    def to_instruments(self) -> list[InstrumentInfo]:
        result: list[InstrumentInfo] = []

        if self.category == "spot":
            for raw_item in self.items:
                item = msgspec.convert(raw_item, type=BybitSpotInfoItem)
                info = item.to_info(raw_item)
                if info is not None:
                    result.append(info)
            return result

        if self.category == "linear":
            for raw_item in self.items:
                item = msgspec.convert(raw_item, type=BybitPerpInfoItem)
                info = item.to_info(raw_item)
                if info is not None:
                    result.append(info)
            return result

        raise ValueError(f"Unsupported Bybit category: {self.category}")


_EXCLUDED_PERPETUAL_TYPES = ("stock", "commodity", "forex", "ETF")
