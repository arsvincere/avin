# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.gateway.bybit.error import BybitHttpError, BybitWsError


def test_bybit_errors_attributes_and_str() -> None:
    http_err = BybitHttpError(10001, "Invalid symbol", "/v5/market/kline")
    assert http_err.code == 10001
    assert http_err.message == "Invalid symbol"
    assert http_err.endpoint == "/v5/market/kline"
    assert (
        str(http_err)
        == "Bybit API error [10001] at /v5/market/kline: Invalid symbol"
    )

    ws_err = BybitWsError("Auth failed", "private")
    assert ws_err.message == "Auth failed"
    assert ws_err.channel == "private"
    assert str(ws_err) == "Bybit WS error [private]: Auth failed"
