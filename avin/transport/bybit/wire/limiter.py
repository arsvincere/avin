# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
import logging
import time
from collections import deque
from collections.abc import Mapping

log = logging.getLogger(__name__)


class BybitRateLimiter:
    def __init__(self) -> None:
        self._max_requests = _IP_MAX_REQUESTS
        self._window_sec = _IP_WINDOW_SEC
        self._timestamps: deque[float] = deque()
        self._endpoint_reset_ms: dict[str, int] = {}

    async def acquire(self, endpoint: str | None = None) -> None:
        if endpoint is not None:
            await self._wait_endpoint(endpoint)

        await self._acquire_ip()

    def on_headers(
        self,
        endpoint: str,
        headers: Mapping[str, str],
    ) -> None:
        status_raw = headers.get("X-Bapi-Limit-Status")
        reset_raw = headers.get("X-Bapi-Limit-Reset-Timestamp")
        if status_raw is None or reset_raw is None:
            return

        if int(status_raw) <= 1:
            self._endpoint_reset_ms[endpoint] = int(reset_raw)

    async def wait_retry(
        self,
        endpoint: str,
        attempt: int,
        reason: str,
    ) -> None:
        delay = self._retry_delay(endpoint, attempt)
        log.warning(
            f"Bybit rate limit: {reason} on {endpoint}, retry in {delay:.2f}s"
        )
        await asyncio.sleep(delay)

    def _retry_delay(self, endpoint: str, attempt: int) -> float:
        reset_ms = self._endpoint_reset_ms.pop(endpoint, None)
        if reset_ms is not None:
            now_ms = int(time.time() * 1000)
            if reset_ms > now_ms:
                return (reset_ms - now_ms) / 1000.0 + 0.05

        return _RETRY_BASE_DELAY * (2**attempt)

    async def _wait_endpoint(self, endpoint: str) -> None:
        reset_ms = self._endpoint_reset_ms.get(endpoint)
        if reset_ms is None:
            return

        now_ms = int(time.time() * 1000)
        if reset_ms > now_ms:
            sleep_sec = (reset_ms - now_ms) / 1000.0
            log.debug(f"limit endpoint {endpoint}, sleep {sleep_sec} sec")
            await asyncio.sleep(sleep_sec)

        self._endpoint_reset_ms.pop(endpoint, None)

    async def _acquire_ip(self) -> None:
        while True:
            now = time.monotonic()
            cutoff = now - self._window_sec
            while self._timestamps and self._timestamps[0] <= cutoff:
                self._timestamps.popleft()

            if len(self._timestamps) < self._max_requests:
                self._timestamps.append(now)
                return

            sleep_sec = self._timestamps[0] + self._window_sec - now
            if sleep_sec > 0:
                log.debug(f"limit ip, sleep {sleep_sec} sec")
                await asyncio.sleep(sleep_sec)


_IP_MAX_REQUESTS = 500
_IP_WINDOW_SEC = 5.0
_RETRY_BASE_DELAY = 1.0
