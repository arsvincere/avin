# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import enum

from avin.domain.chrono.timeframe import TimeFrame


class MarketData(enum.Enum):
    BAR_1M = "Bar 1M"
    BAR_5M = "Bar 5M"
    BAR_10M = "Bar 10M"
    BAR_15M = "Bar 15M"
    BAR_1H = "Bar 1H"
    BAR_4H = "Bar 4H"
    BAR_DAY = "Bar D"
    BAR_WEEK = "Bar W"
    BAR_MONTH = "Bar M"

    TICK = "Tick"
    CLUSTER_TIME_1M = "Cluster Time 1M"
    CLUSTER_TIME_5M = "Cluster Time 5M"
    CLUSTER_TIME_1H = "Cluster Time 1H"
    CLUSTER_TIME_DAY = "Cluster Time D"
    CLUSTER_VOL = "Cluster Vol"
    CLUSTER_AMOUNT = "Cluster Amount"
    CLUSTER_TRADES = "Cluster Trades"

    BOOK = "Book"

    TRADE_STATS = "Trade Stats"
    ORDER_STATS = "Order Stats"
    OB_STATS = "OB Stats"

    def __str__(self) -> str:
        return self.value

    @property
    def is_bar(self) -> bool:
        return self in _MD_TF

    @property
    def is_tick(self) -> bool:
        return self is MarketData.TICK

    @property
    def is_cluster(self) -> bool:
        return self in (
            MarketData.CLUSTER_TIME_1M,
            MarketData.CLUSTER_TIME_5M,
            MarketData.CLUSTER_TIME_1H,
            MarketData.CLUSTER_TIME_DAY,
            MarketData.CLUSTER_VOL,
            MarketData.CLUSTER_AMOUNT,
            MarketData.CLUSTER_TRADES,
        )

    @property
    def is_time_cluster(self) -> bool:
        return self in (
            MarketData.CLUSTER_TIME_1M,
            MarketData.CLUSTER_TIME_5M,
            MarketData.CLUSTER_TIME_1H,
            MarketData.CLUSTER_TIME_DAY,
        )

    @property
    def is_vol_cluster(self) -> bool:
        return self in (MarketData.CLUSTER_VOL,)

    @property
    def is_amount_cluster(self) -> bool:
        return self in (MarketData.CLUSTER_AMOUNT,)

    @property
    def is_trades_cluster(self) -> bool:
        return self in (MarketData.CLUSTER_TRADES,)

    def key(self) -> str:
        return self.name.lower()

    def to_tf(self) -> TimeFrame:
        tf = _MD_TF.get(self)
        if tf is None:
            raise ValueError(f"{self} has no timeframe")

        return tf

    @classmethod
    def can_convert(cls, source: MarketData, target: MarketData) -> bool:
        if source is target:
            return False

        if source.is_bar and target.is_bar:
            if source is MarketData.BAR_MONTH:
                return False
            if target is MarketData.BAR_MONTH:
                return source.to_tf() <= TimeFrame.DAY
            return target.to_tf().seconds % source.to_tf().seconds == 0

        if source.is_tick:
            return target in _CLUSTER

        return False

    @classmethod
    def bar_from_tf(cls, tf: TimeFrame) -> MarketData:
        return _TF_BAR[tf]

    @classmethod
    def time_cluster_from_tf(cls, tf: TimeFrame) -> MarketData:
        return _TF_CLUSTER[tf]

    @classmethod
    def from_key(cls, key: str) -> MarketData:
        normalized = key.strip().lower()

        for member in cls:
            if member.key() == normalized:
                return member

        raise ValueError(
            f"Unknown MarketData '{key}'. "
            f"Available: {', '.join(cls._member_names_)}"
        )


_BAR_TF: dict[MarketData, TimeFrame] = {
    MarketData.BAR_1M: TimeFrame.M1,
    MarketData.BAR_5M: TimeFrame.M5,
    MarketData.BAR_10M: TimeFrame.M10,
    MarketData.BAR_15M: TimeFrame.M15,
    MarketData.BAR_1H: TimeFrame.H1,
    MarketData.BAR_4H: TimeFrame.H4,
    MarketData.BAR_DAY: TimeFrame.DAY,
    MarketData.BAR_WEEK: TimeFrame.WEEK,
    MarketData.BAR_MONTH: TimeFrame.MONTH,
}
_TF_BAR: dict[TimeFrame, MarketData] = {tf: md for md, tf in _BAR_TF.items()}

_CLUSTER: set[MarketData] = {
    MarketData.CLUSTER_TIME_1M,
    MarketData.CLUSTER_TIME_5M,
    MarketData.CLUSTER_TIME_1H,
    MarketData.CLUSTER_TIME_DAY,
    MarketData.CLUSTER_VOL,
    MarketData.CLUSTER_AMOUNT,
    MarketData.CLUSTER_TRADES,
}
_CLUSTER_TF: dict[MarketData, TimeFrame] = {
    MarketData.CLUSTER_TIME_1M: TimeFrame.M1,
    MarketData.CLUSTER_TIME_5M: TimeFrame.M5,
    MarketData.CLUSTER_TIME_1H: TimeFrame.H1,
    MarketData.CLUSTER_TIME_DAY: TimeFrame.DAY,
}
_TF_CLUSTER: dict[TimeFrame, MarketData] = {
    tf: md for md, tf in _CLUSTER_TF.items()
}

_MD_TF: dict[MarketData, TimeFrame] = {**_BAR_TF, **_CLUSTER_TF}
