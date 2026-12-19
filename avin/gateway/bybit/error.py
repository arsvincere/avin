# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘


class BybitHttpError(Exception):
    def __init__(self, code: int, message: str, endpoint: str) -> None:
        self.code = code
        self.message = message
        self.endpoint = endpoint
        super().__init__(f"Bybit API error [{code}] at {endpoint}: {message}")


class BybitWsError(Exception):
    def __init__(self, message: str, channel: str) -> None:
        self.message = message
        self.channel = channel
        super().__init__(f"Bybit WS error [{channel}]: {message}")
