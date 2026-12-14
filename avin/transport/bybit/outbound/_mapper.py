from avin.domain.chrono.time import MILLI, Time
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.instrument.category import Category
from avin.domain.market.side import Side
from avin.domain.order.time_in_force import TimeInForce


class OutMapper:
    @staticmethod
    def category(category: Category) -> str:
        cat = _CATEGORY.get(category)
        if cat is None:
            raise ValueError(f"Unsupported Bybit category: {category}")

        return cat

    @staticmethod
    def time(time: Time) -> int:
        return time.ts // MILLI

    @staticmethod
    def side(side: Side) -> str:
        return "Buy" if side is Side.BUY else "Sell"

    @staticmethod
    def direction(side: Side) -> int:
        dir = _DIRECTION.get(side)
        if dir is None:
            raise ValueError(f"Unsupported Bybit direction: {side}")

        return dir

    @staticmethod
    def timeframe(tf: TimeFrame) -> str:
        interval = _TIMEFRAME.get(tf)
        if interval is None:
            raise ValueError(f"Unsupported Bybit timeframe: {tf}")

        return interval

    @staticmethod
    def tif(time_in_force: TimeInForce) -> str:
        tif = _TIF.get(time_in_force)
        if tif is None:
            raise ValueError(
                f"Unsupported Bybit time in force: {time_in_force}"
            )

        return tif


_CATEGORY: dict[Category, str] = {
    Category.SPOT: "spot",
    Category.PERPETUAL: "linear",
}

_DIRECTION: dict[Side, int] = {
    Side.BUY: 1,  # срабатывает при росте до triggerPrice (стоп-покупка)
    Side.SELL: 2,  # срабатывает при падении до triggerPrice (стоп-продажа)
}

_TIF: dict[TimeInForce, str] = {
    TimeInForce.GTC: "GTC",
    TimeInForce.IOC: "IOC",
    TimeInForce.FOK: "FOK",
    TimeInForce.POST_ONLY: "PostOnly",
}

_TIMEFRAME: dict[TimeFrame, str] = {
    TimeFrame.M1: "1",
    TimeFrame.M5: "5",
    TimeFrame.M15: "15",
    TimeFrame.H1: "60",
    TimeFrame.H4: "240",
    TimeFrame.DAY: "D",
    TimeFrame.WEEK: "W",
    TimeFrame.MONTH: "M",
}
