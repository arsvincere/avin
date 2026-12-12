# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import hmac
import logging
import time
from collections.abc import Callable, Sequence
from typing import Any

import msgspec
import websockets
from websockets.asyncio.client import ClientConnection
from websockets.exceptions import ConnectionClosed

from avin.gateway.bybit.error import BybitWsError

log = logging.getLogger(__name__)


class BybitChannel:
    def __init__(
        self,
        name: str,
        tag: str,
        url: str,
        on_message: Callable[[str, dict[str, Any]], None],
        api_key: str | None,
        api_secret: str | None,
        batch_size: int = 100,
    ) -> None:
        self._name = name
        self._tag = tag
        self._url = url
        self._on_message = on_message
        self._api_key = api_key
        self._api_secret = api_secret
        self._batch_size = batch_size

        self._ws: ClientConnection | None = None
        self._topics: set[str] = set()
        self._task: asyncio.Task[None] | None = None
        self._ready = asyncio.Event()
        self._closed = False

    def start(self) -> None:
        if self._task is not None and not self._task.done():
            return

        self._closed = False
        self._task = asyncio.create_task(self._run(), name=f"ws-{self._name}")

    async def stop(self) -> None:
        self._closed = True
        self._ready.clear()

        if self._ws is not None:
            await self._ws.close()
            self._ws = None

        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None

    async def subscribe(self, topics: Sequence[str]) -> None:
        new_topics = [t for t in topics if t not in self._topics]
        if not new_topics:
            return

        self._topics.update(new_topics)
        if self._ws is not None and self._ready.is_set():
            await self._send_op("subscribe", new_topics)

    async def unsubscribe(self, topics: Sequence[str]) -> None:
        existing = [t for t in topics if t in self._topics]
        if not existing:
            return

        self._topics.difference_update(existing)
        if self._ws is not None and self._ready.is_set():
            await self._send_op("unsubscribe", existing)

    async def _run(self) -> None:
        while not self._closed:
            ping_task: asyncio.Task[None] | None = None
            try:
                async with websockets.connect(self._url) as ws:
                    self._ws = ws
                    if self._api_key is not None:
                        await self._authenticate(ws)

                    if self._topics:
                        await self._send_op("subscribe", sorted(self._topics))

                    self._ready.set()
                    ping_task = asyncio.create_task(self._ping_loop(ws))

                    async for raw in ws:
                        self._handle_raw(raw)

            except asyncio.CancelledError:
                raise
            except ConnectionClosed as exc:
                if not self._closed:
                    log.warning(
                        f"Bybit WS [{self._name}] closed: "
                        f"code={exc.code} reason={exc.reason}"
                    )
            except Exception as exc:
                if not self._closed:
                    log.error(f"Bybit WS [{self._name}] error: {exc}")
            finally:
                self._ready.clear()
                self._ws = None
                if ping_task is not None:
                    ping_task.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await ping_task

            if not self._closed:
                await asyncio.sleep(_RECONNECT_DELAY)

    async def _authenticate(self, ws: ClientConnection) -> None:
        if not self._api_key or not self._api_secret:
            raise BybitWsError(
                "API key and secret are required for private channel",
                self._name,
            )

        expires = int(time.time() * 1000) + _AUTH_EXPIRES_MS
        sign_str = f"GET/realtime{expires}"
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            sign_str.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        payload = {
            "op": "auth",
            "args": [self._api_key, expires, signature],
        }
        await ws.send(msgspec.json.encode(payload).decode("utf-8"))

        raw_resp = await ws.recv()
        resp = _MSG_DECODER.decode(raw_resp)
        if resp.get("op") != "auth" or resp.get("success") is not True:
            ret_msg = str(resp.get("ret_msg", "Authentication failed"))
            raise BybitWsError(f"Auth failed: {ret_msg}", self._name)

    async def _ping_loop(self, ws: ClientConnection) -> None:
        payload = msgspec.json.encode({"op": "ping"}).decode("utf-8")
        while not self._closed:
            await asyncio.sleep(_PING_INTERVAL)
            await ws.send(payload)

    async def _send_op(self, op: str, topics: Sequence[str]) -> None:
        if self._ws is None:
            return

        total = len(topics)
        for idx in range(0, total, self._batch_size):
            batch = list(topics[idx : idx + self._batch_size])
            payload = {"op": op, "args": batch}
            await self._ws.send(msgspec.json.encode(payload).decode("utf-8"))
            if idx + self._batch_size < total:
                await asyncio.sleep(_BATCH_DELAY)

    def _handle_raw(self, raw: str | bytes) -> None:
        msg = _MSG_DECODER.decode(raw)

        op = msg.get("op")
        if op in ("pong", "ping"):
            return

        if op in ("auth", "subscribe", "unsubscribe"):
            if msg.get("success") is False:
                ret_msg = str(msg.get("ret_msg", "Operation failed"))
                log.error(f"Bybit WS [{self._name}] {op} failed: {ret_msg}")
            return

        if "topic" in msg and "data" in msg:
            self._on_message(self._tag, msg)


_PING_INTERVAL = 20.0
_BATCH_DELAY = 0.05
_RECONNECT_DELAY = 2.0
_AUTH_EXPIRES_MS = 10_000
_MSG_DECODER = msgspec.json.Decoder(dict[str, Any])
