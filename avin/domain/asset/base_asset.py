# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from abc import ABC, abstractmethod

from avin.domain.asset.loader import Loader
from avin.domain.chart.chart import Chart
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.instrument.symbol import Symbol
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity


class BaseAsset(ABC):
    @abstractmethod
    def __init__(
        self,
        info: InstrumentInfo,
        loader: Loader | None = None,
    ) -> None:
        self._info = info
        self._loader = loader
        self._charts: dict[TimeFrame, Chart] = {}

    def __str__(self) -> str:
        return str(self._info.iid)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, BaseAsset):
            return NotImplemented

        return self.iid == other.iid

    def __hash__(self) -> int:
        return hash(self.iid)

    @property
    def iid(self) -> InstrumentId:
        return self._info.iid

    @property
    def symbol(self) -> Symbol:
        return self._info.iid.symbol

    @property
    def provider(self) -> Provider:
        return self._info.provider

    @property
    def exchange(self) -> Exchange:
        return self._info.exchange

    @property
    def category(self) -> Category:
        return self._info.category

    @property
    def ticker(self) -> Ticker:
        return self._info.ticker

    @property
    def name(self) -> str:
        return self._info.name

    @property
    def currency(self) -> str:
        return self._info.currency

    @property
    def price_step(self) -> Price:
        return self._info.price_step

    @property
    def qty_step(self) -> Quantity:
        return self._info.qty_step

    @property
    def charts(self) -> dict[TimeFrame, Chart]:
        return dict(self._charts)

    @property
    def info(self) -> InstrumentInfo:
        return self._info

    def has_chart(self, tf: TimeFrame) -> bool:
        return tf in self._charts

    def chart(self, tf: TimeFrame) -> Chart | None:
        return self._charts.get(tf)

    def set_chart(self, chart: Chart) -> None:
        if chart.iid != self._info.iid:
            raise ValueError(
                f"Chart iid '{chart.iid}' does not match "
                f"asset iid '{self._info.iid}'"
            )

        self._charts[chart.tf] = chart

    def load_chart(self, tf: TimeFrame, bars_count: int) -> Chart:
        if self._loader is None:
            raise RuntimeError(f"Loader is not configured for '{self}'")

        chart = self._loader.load_chart(tf, bars_count)
        self._charts[tf] = chart

        return chart

    def load_chart_range(self, tf: TimeFrame, time_range: TimeRange) -> Chart:
        if self._loader is None:
            raise RuntimeError(f"Loader is not configured for '{self}'")

        chart = self._loader.load_chart_range(tf, time_range)
        self._charts[tf] = chart

        return chart
