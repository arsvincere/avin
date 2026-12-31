# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

import polars as pl
from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.data.df import DfMapper
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import Symbol
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity

_DATA_DIR = Path(__file__).resolve().parent / "data"

PERPETUAL_SYMBOL = Symbol.parse("BYBIT.PERPETUAL.BTCUSDT")
SPOT_SYMBOL = Symbol.parse("BYBIT.SPOT.BTCUSDT")

PERPETUAL_INFO = InstrumentInfo(
    provider=Provider.BYBIT,
    symbol=PERPETUAL_SYMBOL,
    name="BTCUSDT Perpetual",
    currency="USDT",
    price_step=Price(0.1),
    qty_step=Quantity(0.001),
    raw_info={"symbol": "BTCUSDT"},
)

SPOT_INFO = InstrumentInfo(
    provider=Provider.BYBIT,
    symbol=SPOT_SYMBOL,
    name="BTCUSDT Spot",
    currency="USDT",
    price_step=Price(0.01),
    qty_step=Quantity(0.00001),
    raw_info={"symbol": "BTCUSDT"},
)


def df(tf: TimeFrame) -> pl.DataFrame:
    md = MarketData.bar_from_tf(tf)
    path = _DATA_DIR / f"{md.key()}.parquet"
    return pl.read_parquet(path)


def bars(tf: TimeFrame) -> list[Bar]:
    return DfMapper.to_bars(df(tf))


def chart(tf: TimeFrame, symbol: Symbol = PERPETUAL_SYMBOL) -> Chart:
    return Chart(symbol, tf, bars(tf))
