# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
import gzip
import hashlib
import hmac
import logging
import time
from collections import deque
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlencode

import aiohttp
import msgspec

from avin.gateway.bybit.error import BybitHttpError

log = logging.getLogger(__name__)


class BybitHttp:
    def __init__(
        self,
        api_key: str | None,
        api_secret: str | None,
    ) -> None:
        self._api_key = api_key
        self._api_secret = api_secret
        self._session: aiohttp.ClientSession | None = None
        self._ip_limiter = _IpRateLimiter(_IP_MAX_REQUESTS, _IP_WINDOW_SEC)
        self._endpoint_reset_ms: dict[str, int] = {}

    async def open(self) -> None:
        if self._session is not None and not self._session.closed:
            return

        timeout = aiohttp.ClientTimeout(total=_REQUEST_TIMEOUT_SEC)
        self._session = aiohttp.ClientSession(timeout=timeout)

    async def close(self) -> None:
        if self._session is not None and not self._session.closed:
            await self._session.close()

        self._session = None

    async def fetch_raw_instruments(
        self,
        category: str,
        symbol: str | None = None,
        cursor: str | None = None,
        limit: int = 1000,
    ) -> dict[str, Any]:
        params: dict[str, str] = {
            "category": category,
            "limit": str(limit),
        }
        if symbol is not None:
            params["symbol"] = symbol
        if cursor:
            params["cursor"] = cursor

        return await self._get_public("/v5/market/instruments-info", params)

    async def fetch_raw_bars(
        self,
        category: str,
        symbol: str,
        interval: str,
        start: int,
        end: int,
        limit: int,
    ) -> list[list[str]]:
        params = {
            "category": category,
            "symbol": symbol,
            "interval": interval,
            "start": str(start),
            "end": str(end),
            "limit": str(limit),
        }
        result = await self._get_public("/v5/market/kline", params)

        return result["list"]

    async def fetch_raw_ticks_csv(self, url: str) -> str | None:
        session = self._require_session()
        await self._ip_limiter.acquire()

        async with session.get(url) as resp:
            if resp.status == 404:
                return None

            if resp.status != 200:
                msg = resp.reason or "HTTP error"
                raise BybitHttpError(resp.status, msg, url)

            raw = await resp.read()

        return await asyncio.to_thread(_decompress_csv, raw)

    async def fetch_raw_account_info(self) -> dict[str, Any]:
        return await self._get_private("/v5/user/query-api", {})

    async def fetch_raw_balances(
        self, account_type: str
    ) -> list[dict[str, Any]]:
        params = {"accountType": account_type}
        result = await self._get_private("/v5/account/wallet-balance", params)

        return result["list"]

    async def fetch_raw_open_orders(
        self,
        category: str,
        symbol: str | None = None,
        settle_coin: str | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, str] = {"category": category}
        if symbol is not None:
            params["symbol"] = symbol
        if settle_coin is not None:
            params["settleCoin"] = settle_coin

        result = await self._get_private("/v5/order/realtime", params)

        return result["list"]

    async def fetch_raw_order_history(
        self,
        category: str,
        from_time: int,
        till_time: int,
    ) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        cursor = ""

        while True:
            params: dict[str, str] = {
                "category": category,
                "startTime": str(from_time),
                "endTime": str(till_time),
                "limit": "50",
            }
            if cursor:
                params["cursor"] = cursor

            result = await self._get_private("/v5/order/history", params)
            items.extend(result["list"])
            cursor = str(result.get("nextPageCursor", ""))
            if not cursor:
                break

        return items

    async def fetch_raw_fill_history(
        self,
        category: str,
        from_time: int,
        till_time: int,
        order_link_id: str | None = None,
    ) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        cursor = ""

        while True:
            params: dict[str, str] = {
                "category": category,
                "startTime": str(from_time),
                "endTime": str(till_time),
                "limit": "100",
            }
            if order_link_id is not None:
                params["orderLinkId"] = order_link_id
            if cursor:
                params["cursor"] = cursor

            result = await self._get_private("/v5/execution/list", params)
            items.extend(result["list"])
            cursor = str(result.get("nextPageCursor", ""))
            if not cursor:
                break

        return items

    async def fetch_raw_positions(
        self,
        category: str,
        symbol: str | None = None,
        settle_coin: str | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, str] = {"category": category}
        if symbol is not None:
            params["symbol"] = symbol
        if settle_coin is not None:
            params["settleCoin"] = settle_coin

        result = await self._get_private("/v5/position/list", params)

        return result["list"]

    async def post_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post_private("/v5/order/create", payload)

    async def amend_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post_private("/v5/order/amend", payload)

    async def cancel_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._post_private("/v5/order/cancel", payload)

    # ── Internal ────────────────────────────────────────────────────────────

    async def _get_public(
        self,
        endpoint: str,
        params: dict[str, str],
    ) -> dict[str, Any]:
        query = urlencode(params)
        url = f"{_BASE_URL}{endpoint}"
        if query:
            url = f"{url}?{query}"

        return await self._request(
            method="GET",
            endpoint=endpoint,
            url=url,
            sign_payload="",
            body=None,
            is_private=False,
        )

    async def _get_private(
        self,
        endpoint: str,
        params: dict[str, str],
    ) -> dict[str, Any]:
        query = urlencode(params)
        url = f"{_BASE_URL}{endpoint}"
        if query:
            url = f"{url}?{query}"

        return await self._request(
            method="GET",
            endpoint=endpoint,
            url=url,
            sign_payload=query,
            body=None,
            is_private=True,
        )

    async def _post_private(
        self,
        endpoint: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        body = msgspec.json.encode(payload).decode("utf-8")
        url = f"{_BASE_URL}{endpoint}"

        return await self._request(
            method="POST",
            endpoint=endpoint,
            url=url,
            sign_payload=body,
            body=body,
            is_private=True,
        )

    async def _request(
        self,
        method: str,
        endpoint: str,
        url: str,
        sign_payload: str,
        body: str | None,
        is_private: bool,
    ) -> dict[str, Any]:
        session = self._require_session()

        for attempt in range(_MAX_RATE_LIMIT_RETRIES):
            await self._wait_endpoint_limit(endpoint)
            await self._ip_limiter.acquire()

            headers: dict[str, str] | None = None
            if is_private:
                headers = self._auth_headers(sign_payload)
                if body is not None:
                    headers["Content-Type"] = "application/json"

            async with session.request(
                method, url, data=body, headers=headers
            ) as resp:
                self._update_endpoint_limit(endpoint, resp.headers)

                if resp.status == 429:
                    wait_sec = self._retry_wait_sec(endpoint, attempt)
                    log.warning(
                        f"Bybit HTTP 429 on {endpoint}, "
                        f"retry in {wait_sec:.2f}s"
                    )
                    await asyncio.sleep(wait_sec)
                    continue

                raw = await resp.read()

            data = _MSG_DECODER.decode(raw)
            code = int(data["retCode"])
            if code == _ERR_TOO_MANY_VISITS:
                wait_sec = self._retry_wait_sec(endpoint, attempt)
                log.warning(
                    f"Bybit rate limit (10006) on {endpoint}, "
                    f"retry in {wait_sec:.2f}s"
                )
                await asyncio.sleep(wait_sec)
                continue

            if code != 0:
                msg = str(data.get("retMsg", "Unknown error"))
                raise BybitHttpError(code, msg, endpoint)

            return data["result"]

        raise BybitHttpError(
            _ERR_TOO_MANY_VISITS,
            "Rate limit retries exhausted",
            endpoint,
        )

    async def _wait_endpoint_limit(self, endpoint: str) -> None:
        reset_ms = self._endpoint_reset_ms.get(endpoint)
        if reset_ms is None:
            return

        now_ms = int(time.time() * 1000)
        if reset_ms > now_ms:
            await asyncio.sleep((reset_ms - now_ms) / 1000.0)

        self._endpoint_reset_ms.pop(endpoint, None)

    def _update_endpoint_limit(
        self,
        endpoint: str,
        headers: Mapping[str, str],
    ) -> None:
        status_raw = headers.get("X-Bapi-Limit-Status")
        reset_raw = headers.get("X-Bapi-Limit-Reset-Timestamp")
        if status_raw is None or reset_raw is None:
            return

        remaining = int(status_raw)
        if remaining <= 1:
            self._endpoint_reset_ms[endpoint] = int(reset_raw)

    def _retry_wait_sec(self, endpoint: str, attempt: int) -> float:
        reset_ms = self._endpoint_reset_ms.pop(endpoint, None)
        if reset_ms is not None:
            now_ms = int(time.time() * 1000)
            if reset_ms > now_ms:
                return (reset_ms - now_ms) / 1000.0 + 0.05

        return _RETRY_BASE_DELAY * (2**attempt)

    def _auth_headers(self, payload: str) -> dict[str, str]:
        if not self._api_key or not self._api_secret:
            raise RuntimeError("Bybit API key and secret are required")

        ts = str(int(time.time() * 1000))
        recv_win = str(_RECV_WINDOW)
        sign_str = f"{ts}{self._api_key}{recv_win}{payload}"
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            sign_str.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        return {
            "X-BAPI-API-KEY": self._api_key,
            "X-BAPI-TIMESTAMP": ts,
            "X-BAPI-RECV-WINDOW": recv_win,
            "X-BAPI-SIGN": signature,
        }

    def _require_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            raise RuntimeError("BybitHttp session is not open")

        return self._session


class _IpRateLimiter:
    def __init__(self, max_requests: int, window_sec: float) -> None:
        self._max_requests = max_requests
        self._window_sec = window_sec
        self._timestamps: deque[float] = deque()

    async def acquire(self) -> None:
        while True:
            now = time.monotonic()
            cutoff = now - self._window_sec
            while self._timestamps and self._timestamps[0] <= cutoff:
                self._timestamps.popleft()

            if len(self._timestamps) < self._max_requests:
                self._timestamps.append(now)
                return

            sleep_for = self._timestamps[0] + self._window_sec - now
            if sleep_for > 0:
                await asyncio.sleep(sleep_for)


def _decompress_csv(raw: bytes) -> str:
    return gzip.decompress(raw).decode("utf-8")


_BASE_URL = "https://api.bybit.com"
_REQUEST_TIMEOUT_SEC = 10
_RECV_WINDOW = 5000
_IP_MAX_REQUESTS = 500
_IP_WINDOW_SEC = 5.0
_MAX_RATE_LIMIT_RETRIES = 3
_RETRY_BASE_DELAY = 0.5
_ERR_TOO_MANY_VISITS = 10006
_MSG_DECODER = msgspec.json.Decoder(dict[str, Any])
