# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import polars as pl
from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.time.timeframe import TimeFrame
from avin.service.df import DfMapper

_DATA_DIR = Path(__file__).resolve().parent / "data"

PERPETUAL_IID = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
SPOT_IID = InstrumentId.parse("BYBIT.SPOT.BTCUSDT")

PERPETUAL_INFO = InstrumentInfo(
    provider=Provider.BYBIT,
    iid=PERPETUAL_IID,
    name="BTCUSDT Perpetual",
    currency="USDT",
    price_step=Price(0.1),
    quantity_step=Quantity(0.001),
    raw_info={"symbol": "BTCUSDT"},
)

SPOT_INFO = InstrumentInfo(
    provider=Provider.BYBIT,
    iid=SPOT_IID,
    name="BTCUSDT Spot",
    currency="USDT",
    price_step=Price(0.01),
    quantity_step=Quantity(0.00001),
    raw_info={"symbol": "BTCUSDT"},
)


def df(tf: TimeFrame) -> pl.DataFrame:
    md = MarketData.from_tf(tf)
    path = _DATA_DIR / f"{md.key()}.parquet"
    return pl.read_parquet(path)


def bars(tf: TimeFrame) -> list[Bar]:
    return DfMapper.to_bars(df(tf))


def chart(tf: TimeFrame, iid: InstrumentId = PERPETUAL_IID) -> Chart:
    return Chart(iid, tf, bars(tf))
