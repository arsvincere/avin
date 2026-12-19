# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from enum import StrEnum


class TimeInForce(StrEnum):
    #: Day — active until the end of the current trading session.
    DAY = "day"
    #: Good Till Cancel — active until filled or manually canceled.
    GTC = "gtc"
    #: Immediate Or Cancel — fill available immediately, cancel rest.
    IOC = "ioc"
    #: Fill Or Kill — fill 100% immediately or cancel entirely.
    FOK = "fok"
    #: Post Only — place in order book as maker only, reject if taker.
    POST_ONLY = "post_only"
