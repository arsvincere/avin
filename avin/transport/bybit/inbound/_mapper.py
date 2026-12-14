# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘


from avin.domain.chrono.time import MILLI, Time
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.instrument.category import Category
from avin.domain.market.amount import Amount
from avin.domain.market.direction import Direction
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.order.kind import OrderKind
from avin.domain.order.status import OrderStatus
from avin.domain.order.time_in_force import TimeInForce


class InMapper:
    @staticmethod
    def category(raw_category: str) -> Category:
        cat = _CATEGORY.get(raw_category)
        if cat is None:
            raise ValueError(f"Unknown Bybit category: {raw_category}")

        return cat

    @staticmethod
    def time(raw_ms: int | str) -> Time:
        return Time(int(raw_ms) * MILLI)

    @staticmethod
    def price(raw_price: str) -> Price | None:
        # Bybit V5 по всему API присылает числа строками и
        # использует "" или "0" / "0.00" как признак отсутствующего значения
        # для стоп прайс например в обычном лимитном ордере...

        if not raw_price:
            return None

        price = Price.from_str(raw_price)
        return None if price.is_zero else price

    @staticmethod
    def quantity(raw_qty: str) -> Quantity:
        if not raw_qty:
            return Quantity.ZERO

        return Quantity.from_str(raw_qty)

    @staticmethod
    def amount(raw_amount: str) -> Amount:
        if not raw_amount:
            return Amount.ZERO

        return Amount.from_str(raw_amount)

    @staticmethod
    def timeframe(raw_timeframe: str) -> TimeFrame:
        tf = _TIMEFRAME.get(raw_timeframe)
        if tf is None:
            raise ValueError(f"Unknown Bybit interval: {raw_timeframe}")

        return tf

    @staticmethod
    def order_kind(
        raw_order_type: str,
        raw_stop_type: str,
    ) -> OrderKind:
        is_stop = bool(raw_stop_type) and raw_stop_type != "UNKNOWN"
        if is_stop:
            if raw_order_type == "Market":
                return OrderKind.STOP
            if raw_order_type == "Limit":
                return OrderKind.STOP_LIMIT
        else:
            if raw_order_type == "Market":
                return OrderKind.MARKET
            if raw_order_type == "Limit":
                return OrderKind.LIMIT

        raise ValueError(
            f"Unknown Bybit order type: {raw_order_type} "
            f"(stopOrderType={raw_stop_type!r})"
        )

    @staticmethod
    def order_status(raw_status: str) -> OrderStatus:
        status = _ORDER_STATUS.get(raw_status)
        if status is None:
            raise ValueError(f"Unknown Bybit orderStatus: {raw_status}")

        return status

    @staticmethod
    def tif(raw_tif: str) -> TimeInForce:
        tif = _TIF.get(raw_tif)
        if tif is None:
            raise ValueError(f"Unknown Bybit timeInForce: {raw_tif}")

        return tif

    @staticmethod
    def direction(raw_side: str) -> Direction | None:
        if raw_side == "Buy":
            return Direction.LONG

        if raw_side == "Sell":
            return Direction.SHORT

        # Bybit шлет "" для нулевых позиций, когда закрылась
        return None


_TIMEFRAME: dict[str, TimeFrame] = {
    "1": TimeFrame.M1,
    "5": TimeFrame.M5,
    "15": TimeFrame.M15,
    "60": TimeFrame.H1,
    "240": TimeFrame.H4,
    "D": TimeFrame.DAY,
    "W": TimeFrame.WEEK,
    "M": TimeFrame.MONTH,
}

_CATEGORY: dict[str, Category] = {
    "spot": Category.SPOT,
    "linear": Category.PERPETUAL,
}

_ORDER_STATUS: dict[str, OrderStatus] = {
    "New": OrderStatus.POSTED,
    "Untriggered": OrderStatus.POSTED,
    "Triggered": OrderStatus.TRIGGERED,
    "PartiallyFilled": OrderStatus.PARTIAL,
    "Filled": OrderStatus.FILLED,
    "Cancelled": OrderStatus.CANCELED,
    "Deactivated": OrderStatus.CANCELED,
    "Rejected": OrderStatus.REJECTED,
}

_TIF: dict[str, TimeInForce] = {
    "": TimeInForce.GTC,
    "GTC": TimeInForce.GTC,
    "IOC": TimeInForce.IOC,
    "FOK": TimeInForce.FOK,
    "PostOnly": TimeInForce.POST_ONLY,
}
