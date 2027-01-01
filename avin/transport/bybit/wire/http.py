# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import hashlib
import hmac
import logging
import time
from typing import Any
from urllib.parse import urlencode

import aiohttp
import msgspec

from avin.transport.bybit.error import BybitHttpError
from avin.transport.bybit.inbound.account import BybitHttpAccountResponse
from avin.transport.bybit.inbound.balance import BybitHttpBalanceResponse
from avin.transport.bybit.inbound.bar import BybitHttpBarResponse
from avin.transport.bybit.inbound.fill import (
    BybitFillItem,
    BybitHttpFillResponse,
)
from avin.transport.bybit.inbound.instrument import (
    BybitHttpInstrumentResponse,
)
from avin.transport.bybit.inbound.order import (
    BybitHttpOrderResponse,
    BybitOrderItem,
)
from avin.transport.bybit.inbound.position import BybitHttpPositionResponse
from avin.transport.bybit.wire.limiter import BybitRateLimiter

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
        self._limiter = BybitRateLimiter()

    async def open(self) -> None:
        if self._session is not None and not self._session.closed:
            return

        timeout = aiohttp.ClientTimeout(total=_REQUEST_TIMEOUT_SEC)
        self._session = aiohttp.ClientSession(timeout=timeout)

    async def close(self) -> None:
        if self._session is not None and not self._session.closed:
            await self._session.close()

        self._session = None

    async def fetch_instruments(
        self,
        category: str,
        ticker: str | None = None,
        cursor: str | None = None,
        limit: int = 1000,
    ) -> BybitHttpInstrumentResponse:
        params: dict[str, str] = {
            "category": category,
            "limit": str(limit),
        }
        if ticker is not None:
            params["symbol"] = ticker
        if cursor:
            params["cursor"] = cursor

        return await self._get_public(
            "/v5/market/instruments-info",
            params,
            BybitHttpInstrumentResponse,
        )

    async def fetch_bars(
        self,
        category: str,
        ticker: str,
        interval: str,
        start: int,
        end: int,
        limit: int,
    ) -> BybitHttpBarResponse:
        params = {
            "category": category,
            "symbol": ticker,
            "interval": interval,
            "start": str(start),
            "end": str(end),
            "limit": str(limit),
        }
        return await self._get_public(
            "/v5/market/kline",
            params,
            BybitHttpBarResponse,
        )

    async def fetch_ticks_csv(self, url: str) -> bytes | None:
        session = self._require_session()
        await self._limiter.acquire()

        async with session.get(url, timeout=_CSV_TIMEOUT) as resp:
            if resp.status == _HTTP_NOT_FOUND:
                return None

            if resp.status != _HTTP_OK:
                msg = resp.reason or "HTTP error"
                raise BybitHttpError(resp.status, msg, url)

            return await resp.read()

    async def fetch_account_info(self) -> BybitHttpAccountResponse:
        return await self._get_private(
            "/v5/user/query-api",
            {},
            BybitHttpAccountResponse,
        )

    async def fetch_balances(
        self,
        account_type: str,
    ) -> BybitHttpBalanceResponse:
        params = {"accountType": account_type}
        return await self._get_private(
            "/v5/account/wallet-balance",
            params,
            BybitHttpBalanceResponse,
        )

    async def fetch_open_orders(
        self,
        category: str,
        ticker: str | None = None,
        settle_coin: str | None = None,
    ) -> BybitHttpOrderResponse:
        params: dict[str, str] = {
            "category": category,
            "limit": "50",
        }
        if ticker is not None:
            params["symbol"] = ticker
        if settle_coin is not None:
            params["settleCoin"] = settle_coin

        return await self._get_private(
            "/v5/order/realtime",
            params,
            BybitHttpOrderResponse,
        )

    async def fetch_order_history(
        self,
        category: str,
        from_time: int,
        till_time: int,
    ) -> BybitHttpOrderResponse:
        items: list[BybitOrderItem] = []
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

            resp = await self._get_private(
                "/v5/order/history",
                params,
                BybitHttpOrderResponse,
            )
            items.extend(resp.items)
            cursor = resp.next_page_cursor
            if not cursor:
                break

        return BybitHttpOrderResponse(category=category, items=items)

    async def fetch_fill_history(
        self,
        category: str,
        from_time: int,
        till_time: int,
        order_link_id: str | None = None,
    ) -> BybitHttpFillResponse:
        items: list[BybitFillItem] = []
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

            resp = await self._get_private(
                "/v5/execution/list",
                params,
                BybitHttpFillResponse,
            )
            items.extend(resp.items)
            cursor = resp.next_page_cursor
            if not cursor:
                break

        return BybitHttpFillResponse(category=category, items=items)

    async def fetch_positions(
        self,
        category: str,
        ticker: str | None = None,
        settle_coin: str | None = None,
    ) -> BybitHttpPositionResponse:
        params: dict[str, str] = {"category": category}
        if ticker is not None:
            params["symbol"] = ticker
        if settle_coin is not None:
            params["settleCoin"] = settle_coin

        return await self._get_private(
            "/v5/position/list",
            params,
            BybitHttpPositionResponse,
        )

    async def post_order(self, payload: dict[str, Any]) -> None:
        await self._post_private("/v5/order/create", payload)

    async def amend_order(self, payload: dict[str, Any]) -> None:
        await self._post_private("/v5/order/amend", payload)

    async def cancel_order(self, payload: dict[str, Any]) -> None:
        await self._post_private("/v5/order/cancel", payload)

    # ── Internal ────────────────────────────────────────────────────────────

    async def _get_public[T](
        self,
        endpoint: str,
        params: dict[str, str],
        result_type: type[T],
    ) -> T:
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
            result_type=result_type,
        )

    async def _get_private[T](
        self,
        endpoint: str,
        params: dict[str, str],
        result_type: type[T],
    ) -> T:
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
            result_type=result_type,
        )

    async def _post_private(
        self,
        endpoint: str,
        payload: dict[str, Any],
    ) -> None:
        body = msgspec.json.encode(payload).decode("utf-8")
        url = f"{_BASE_URL}{endpoint}"

        await self._request(
            method="POST",
            endpoint=endpoint,
            url=url,
            sign_payload=body,
            body=body,
            is_private=True,
            result_type=_EmptyResult,
        )

    async def _request[T](
        self,
        method: str,
        endpoint: str,
        url: str,
        sign_payload: str,
        body: str | None,
        is_private: bool,
        result_type: type[T],
    ) -> T:
        log.debug(
            f"method={method} "
            f"endpoint={endpoint} "
            f"url={url} "
            f"sign_payload={sign_payload} "
            f"body={body} "
            f"is_private={is_private} "
            f"result_type={result_type} "
        )
        session = self._require_session()
        envelope_type = _HttpEnvelope[result_type]  # type: ignore[valid-type]

        for attempt in range(_MAX_RATE_LIMIT_RETRIES):
            await self._limiter.acquire(endpoint)

            headers: dict[str, str] | None = None
            if is_private:
                headers = self._auth_headers(sign_payload)
                if body is not None:
                    headers["Content-Type"] = "application/json"

            async with session.request(
                method,
                url,
                data=body,
                headers=headers,
            ) as resp:
                self._limiter.on_headers(endpoint, resp.headers)
                if resp.status == _HTTP_TOO_MANY_REQUESTS:
                    await self._limiter.wait_retry(
                        endpoint, attempt, "HTTP too many requests"
                    )
                    continue

                raw = await resp.read()

            env = msgspec.json.decode(raw, type=envelope_type)
            if env.ret_code == _ERR_TOO_MANY_VISITS:
                await self._limiter.wait_retry(
                    endpoint, attempt, "HTTP error too many visits"
                )
                continue

            if env.ret_code != 0:
                msg = env.ret_msg or "Unknown error"
                raise BybitHttpError(env.ret_code, msg, endpoint)

            assert env.result is not None
            return env.result

        raise BybitHttpError(
            _ERR_TOO_MANY_VISITS,
            "Rate limit retries exhausted",
            endpoint,
        )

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


class _HttpEnvelope[T](msgspec.Struct, frozen=True):
    ret_code: int = msgspec.field(name="retCode")
    ret_msg: str = msgspec.field(name="retMsg", default="")
    result: T | None = None


class _EmptyResult(msgspec.Struct, frozen=True):
    pass


_BASE_URL = "https://api.bybit.com"
_REQUEST_TIMEOUT_SEC = 10
_CSV_TIMEOUT = aiohttp.ClientTimeout(total=1200)
_RECV_WINDOW = 5000
_MAX_RATE_LIMIT_RETRIES = 5
_HTTP_OK = 200
_HTTP_NOT_FOUND = 404
_HTTP_TOO_MANY_REQUESTS = 429
_ERR_TOO_MANY_VISITS = 10006
