# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘


# TODO: привести BybitHttpError и BybitWsError к единой иерархии
# GatewayError в avin/gateway/error.py (Connection / RateLimit / Auth / Order)
# с нормализацией кодов ошибок биржи в человекочитаемые сообщения.
# 1. GatewayError(Exception) — базовое исключение всех коннекторов
#   (несёт venue: Venue, message: str, raw_code: str | int | None = None,
#   raw_message: str = "").
# 2. Типизированные подклассы по семантике реакции ядра:
# 	• GatewayConnectionError(GatewayError) — сеть, таймаут, обрыв сокета,
#     HTTP 5xx (состояние неопределённое — ядро должно оставить заявку в
#     SUBMITTED и сделать сверку/ретрай).
# 	• GatewayRateLimitError(GatewayError) — превышен лимит запросов
#     (HTTP 429 / 10006 — нужно подождать и повторить).
# 	• GatewayAuthError(GatewayError) — невалидный ключ/токен, нет прав на
#     торговлю (фатально, повторы бессмысленны).
# 	• GatewayOrderError(GatewayError) — бизнес-отказ биржи по конкретной
#     операции с ордером (post / amend / cancel: недостаточно средств,
#     неверный шаг цены/объёма, заявка уже исполнена/отменена — в post_order
#     это транслируется в OrderRejected, а в amend_order / cancel_order летит
#     наружу с человекочитаемым описанием и исходным ответом биржи).
# А BybitHttpError и BybitWsError остаются внутренними транспортными
# исключениями внутри avin/gateway/bybit/ (наследуясь от GatewayError),
# и на выходе из BybitExec / BybitHistory / BybitStream маппятся в
# понятные доменные ошибки шлюза.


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
