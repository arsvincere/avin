# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import gzip
import time
from collections.abc import Callable
from typing import Any, Self

import aiohttp
import msgspec
import pytest
from avin.gateway.bybit.bak.bak.transport.http import (
    BybitHttp,
    _IpRateLimiter,
)
from avin.gateway.bybit.bak.error import BybitHttpError


class _FakeResponse:
    def __init__(
        self,
        *,
        status: int = 200,
        reason: str = "OK",
        body: bytes = b"",
        headers: dict[str, str] | None = None,
    ) -> None:
        self.status = status
        self.reason = reason
        self._body = body
        self.headers = headers or {}

    async def read(self) -> bytes:
        return self._body

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *args: object) -> None:
        pass


class _FakeClientSession:
    def __init__(
        self,
        handler: Callable[
            [str, str, str | None, dict[str, str] | None], _FakeResponse
        ],
    ) -> None:
        self._handler = handler
        self.closed = False
        self.calls: list[dict[str, Any]] = []

    def request(
        self,
        method: str,
        url: str,
        *,
        data: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> _FakeResponse:
        self.calls.append(
            {"method": method, "url": url, "data": data, "headers": headers}
        )
        return self._handler(method, url, data, headers)

    def get(self, url: str) -> _FakeResponse:
        self.calls.append({"method": "GET", "url": url})
        return self._handler("GET", url, None, None)

    async def close(self) -> None:
        self.closed = True


def _json_resp(
    result: Any = None,
    *,
    ret_code: int = 0,
    ret_msg: str = "OK",
    status: int = 200,
    headers: dict[str, str] | None = None,
) -> _FakeResponse:
    payload = {"retCode": ret_code, "retMsg": ret_msg, "result": result}
    return _FakeResponse(
        status=status,
        body=msgspec.json.encode(payload),
        headers=headers,
    )


async def test_open_close_and_unopened_guard(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    created: list[_FakeClientSession] = []

    def _session_factory() -> _FakeClientSession:
        sess = _FakeClientSession(lambda *_: _json_resp({}))
        created.append(sess)
        return sess

    monkeypatch.setattr(aiohttp, "ClientSession", _session_factory)

    http = BybitHttp("key", "secret")
    with pytest.raises(RuntimeError, match="session is not open"):
        await http.fetch_raw_instruments("linear")

    await http.open()
    await http.open()  # повторный open — no-op
    assert len(created) == 1

    await http.close()
    assert created[0].closed is True
    await http.close()  # повторный close — no-op


async def test_public_endpoints_and_ticks_csv() -> None:
    http = BybitHttp(None, None)
    csv_gz = gzip.compress(b"col1,col2\n1,2\n")

    def _handler(
        method: str,
        url: str,
        data: str | None,
        headers: dict[str, str] | None,
    ) -> _FakeResponse:
        if "/v5/market/instruments-info" in url:
            return _json_resp({"list": [{"symbol": "BTCUSDT"}]})
        if "/v5/market/kline" in url:
            return _json_resp(
                {"list": [["1700000000000", "1", "2", "1", "2", "10", "20"]]}
            )
        if url.endswith("found.csv.gz"):
            return _FakeResponse(status=200, body=csv_gz)
        if url.endswith("missing.csv.gz"):
            return _FakeResponse(status=404, reason="Not Found")
        return _FakeResponse(status=500, reason="Server Error")

    session = _FakeClientSession(_handler)
    http._session = session  # type: ignore[assignment]

    inst = await http.fetch_raw_instruments(
        "linear", symbol="BTCUSDT", cursor="cur1", limit=500
    )
    assert inst == {"list": [{"symbol": "BTCUSDT"}]}
    assert "symbol=BTCUSDT" in session.calls[-1]["url"]
    assert "cursor=cur1" in session.calls[-1]["url"]

    bars = await http.fetch_raw_bars(
        "linear", "BTCUSDT", "60", 1000, 2000, 10
    )
    assert len(bars) == 1

    base_url = "https://bybit.com"
    assert (
        await http.fetch_raw_ticks_csv(base_url + "found.csv.gz")
        == "col1,col2\n1,2\n"
    )
    assert await http.fetch_raw_ticks_csv(base_url + "missing.csv.gz") is None

    with pytest.raises(BybitHttpError) as exc_info:
        await http.fetch_raw_ticks_csv(base_url + "error.csv.gz")
    assert exc_info.value.code == 500


async def test_private_endpoints_signing_and_missing_credentials() -> None:
    no_creds = BybitHttp(None, None)
    no_creds._session = _FakeClientSession(lambda *_: _json_resp({}))  # type: ignore[assignment]
    with pytest.raises(RuntimeError, match="API key and secret are required"):
        await no_creds.fetch_raw_balances("UNIFIED")

    http = BybitHttp("my_key", "my_secret")
    session = _FakeClientSession(
        lambda *_: _json_resp({"list": [{"ok": True}]})
    )
    http._session = session  # type: ignore[assignment]

    assert await http.post_order({"symbol": "BTCUSDT"}) == {
        "list": [{"ok": True}]
    }
    post_call = session.calls[-1]
    assert post_call["method"] == "POST"
    assert post_call["headers"]["X-BAPI-API-KEY"] == "my_key"
    assert "X-BAPI-SIGN" in post_call["headers"]
    assert post_call["headers"]["Content-Type"] == "application/json"

    await http.amend_order({"symbol": "BTCUSDT"})
    await http.cancel_order({"symbol": "BTCUSDT"})
    assert await http.fetch_raw_balances("UNIFIED") == [{"ok": True}]
    assert await http.fetch_raw_open_orders(
        "linear", symbol="BTCUSDT", settle_coin="USDT"
    ) == [{"ok": True}]
    assert await http.fetch_raw_positions(
        "linear", symbol="BTCUSDT", settle_coin="USDT"
    ) == [{"ok": True}]


async def test_rate_limits_retries_and_api_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sleeps: list[float] = []

    async def _fake_sleep(sec: float) -> None:
        sleeps.append(sec)

    monkeypatch.setattr("asyncio.sleep", _fake_sleep)

    http = BybitHttp("k", "s")
    future_reset = str(int(time.time() * 1000) + 200)
    responses = [
        _FakeResponse(
            status=429,
            headers={
                "X-Bapi-Limit-Status": "0",
                "X-Bapi-Limit-Reset-Timestamp": future_reset,
            },
        ),
        _json_resp(ret_code=10006, ret_msg="Too many visits"),
        _json_resp({"ok": 1}),
    ]
    session = _FakeClientSession(lambda *_: responses.pop(0))
    http._session = session  # type: ignore[assignment]

    res = await http.fetch_raw_instruments("linear")
    assert res == {"ok": 1}
    assert len(sleeps) == 2

    # Ошибка бизнес-логики API (retCode != 0 и != 10006)
    http._session = _FakeClientSession(  # type: ignore[assignment]
        lambda *_: _json_resp(ret_code=110007, ret_msg="Insufficient balance")
    )
    with pytest.raises(BybitHttpError) as err_info:
        await http.fetch_raw_instruments("linear")
    assert err_info.value.code == 110007

    # Исчерпание всех попыток при 429
    http._session = _FakeClientSession(  # type: ignore[assignment]
        lambda *_: _FakeResponse(status=429)
    )
    with pytest.raises(BybitHttpError, match="Rate limit retries exhausted"):
        await http.fetch_raw_instruments("linear")


async def test_ip_rate_limiter_waits_when_window_full(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = 100.0
    slept: list[float] = []

    def _fake_monotonic() -> float:
        return now

    async def _fake_sleep(sec: float) -> None:
        nonlocal now
        slept.append(sec)
        now += sec

    monkeypatch.setattr(time, "monotonic", _fake_monotonic)
    monkeypatch.setattr("asyncio.sleep", _fake_sleep)

    limiter = _IpRateLimiter(max_requests=2, window_sec=5.0)
    await limiter.acquire()
    await limiter.acquire()
    assert slept == []

    # Третий запрос в рамках окна должен подождать 5.0 секунд
    await limiter.acquire()
    assert slept == [pytest.approx(5.0)]
