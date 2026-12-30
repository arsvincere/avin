# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

r"""
AVIN - Ars Vincere (lat. the art of winning) open source analytical trading
platform.

A unified workstation for professional algorithmic and discretionary traders,
providing an end-to-end toolset:
    - Historical market data ingestion and management
    - Statistical profiling & empirical distributions (PDF / CDF / CCDF)
    - High-speed pattern search
    - Lookahead-free backtesting engine
    - Market simulator
    - Custom condition anomaly scanner
    - Terminal with advanced feature visualizations
    - Live algorithmic execution mode

Built on a strictly typed Domain-Driven Design (DDD) core and an event-driven
actor architecture. The single-threaded synchronous kernel runs isolated from
the GUI thread, while asynchronous Ports & Adapters decouple exchanges and
brokers from domain logic.

The system is configured via declarative TOML manifests and backed by Parquet
storage for market data and DuckDB for trades and backtest results.

Enjoy. Conquer the market.
"""

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.account.venue import Venue
from avin.domain.asset.any import AnyAsset
from avin.domain.asset.base_asset import BaseAsset
from avin.domain.asset.perpetual import Perpetual
from avin.domain.asset.spot import Spot
from avin.domain.asset.tradable_asset import TradableAsset
from avin.domain.chart.bar import Bar
from avin.domain.chart.bar_kind import BarKind
from avin.domain.chart.chart import BarAddResult, Chart
from avin.domain.chrono.day import Day
from avin.domain.chrono.time import Time
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.chrono.year import Year
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.data.tick_pack import TickPack
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.instrument.symbol import Symbol
from avin.domain.instrument.ticker import Ticker
from avin.domain.instrument.watchlist import Watchlist
from avin.domain.market.amount import Amount
from avin.domain.market.currency import Currency
from avin.domain.market.direction import Direction
from avin.domain.market.money import Money
from avin.domain.market.price import Price
from avin.domain.market.price_range import PriceRange
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.base import BaseOrder
from avin.domain.order.fill import Fill
from avin.domain.order.kind import OrderKind
from avin.domain.order.limit import LimitOrder
from avin.domain.order.market import MarketOrder
from avin.domain.order.order import AnyOrder, Order
from avin.domain.order.status import OrderStatus
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.domain.order.time_in_force import TimeInForce
from avin.domain.trade.trade import Trade
from avin.platform.analytics.bar.stat import BarFeat
from avin.platform.analytics.facade import Analytics

__all__ = [
    "Account",
    "Amount",
    "Analytics",
    "AnyAsset",
    "AnyOrder",
    "Bar",
    "BarAddResult",
    "BarFeat",
    "BarKind",
    "BarPack",
    "BaseAsset",
    "BaseOrder",
    "Category",
    "Chart",
    "Currency",
    "Day",
    "Direction",
    "Exchange",
    "Fill",
    "Id",
    "InstrumentId",
    "InstrumentInfo",
    "InstrumentPack",
    "LimitOrder",
    "MarketData",
    "MarketOrder",
    "Money",
    "Order",
    "OrderKind",
    "OrderStatus",
    "Perpetual",
    "Position",
    "Price",
    "PriceRange",
    "Provider",
    "Quantity",
    "Side",
    "Spot",
    "StopLimitOrder",
    "StopOrder",
    "Symbol",
    "Tick",
    "TickPack",
    "Ticker",
    "Time",
    "TimeFrame",
    "TimeInForce",
    "TimeRange",
    "TradableAsset",
    "Trade",
    "Venue",
    "Watchlist",
    "Year",
]
