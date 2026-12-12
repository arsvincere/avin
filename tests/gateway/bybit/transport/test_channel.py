# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any, Self

import msgspec
import pytest
from avin.gateway.bybit.error import BybitWsError
from avin.gateway.bybit.transport.channel import BybitChannel


class _FakeSocket:
    def __init__(self, incoming: list[str]) -> None:
        self._incoming = list(incoming)
        self.sent: list[str] = []
        self.closed = False

    async def send(self, payload: str) -> None:
        self.sent.append(payload)

    async def recv(self) -> str:
        return self._incoming.pop(0)

    async def close(self) -> None:
        self.closed = True

    def __aiter__(self) -> AsyncIterator[str]:
        return self._iter_messages()

    async def _iter_messages(self) -> AsyncIterator[str]:
        for item in self._incoming:
            yield item
        # Держим соединение открытым до отмены задачи
        await asyncio.sleep(10)

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *args: object) -> None:
        pass


def test_handle_raw_filters_control_frames_and_dispatches_data() -> None:
    received: list[tuple[str, dict[str, Any]]] = []
    ch = BybitChannel(
        name="public-linear",
        tag="linear",
        url="wss://example.test",
        on_message=lambda tag, msg: received.append((tag, msg)),
        api_key=None,
        api_secret=None,
    )

    ch._handle_raw('{"op": "pong"}')
    ch._handle_raw('{"op": "ping"}')
    ch._handle_raw('{"op": "subscribe", "success": true}')
    ch._handle_raw(
        '{"op": "subscribe", "success": false, "ret_msg": "Invalid topic"}'
    )
    ch._handle_raw('{"topic": "kline.1.BTCUSDT", "data": [{"close": "100"}]}')

    assert len(received) == 1
    assert received[0][0] == "linear"
    assert received[0][1]["topic"] == "kline.1.BTCUSDT"


async def test_channel_authenticate_success_and_failures() -> None:
    ch_no_secret = BybitChannel(
        name="private",
        tag="private",
        url="wss://example.test",
        on_message=lambda *_: None,
        api_key="key",
        api_secret="",
    )
    with pytest.raises(BybitWsError, match="API key and secret are required"):
        await ch_no_secret._authenticate(_FakeSocket([]))  # type: ignore[arg-type]

    ch = BybitChannel(
        name="private",
        tag="private",
        url="wss://example.test",
        on_message=lambda *_: None,
        api_key="my_key",
        api_secret="my_secret",
    )

    bad_sock = _FakeSocket(
        ['{"op": "auth", "success": false, "ret_msg": "Bad sign"}']
    )
    with pytest.raises(BybitWsError, match="Auth failed: Bad sign"):
        await ch._authenticate(bad_sock)  # type: ignore[arg-type]

    ok_sock = _FakeSocket(['{"op": "auth", "success": true}'])
    await ch._authenticate(ok_sock)  # type: ignore[arg-type]
    auth_payload = msgspec.json.decode(ok_sock.sent[0])
    assert auth_payload["op"] == "auth"
    assert auth_payload["args"][0] == "my_key"


async def test_channel_lifecycle_batch_subscribe_and_unsubscribe(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    received: list[tuple[str, dict[str, Any]]] = []
    sock = _FakeSocket(
        ['{"topic": "kline.1.BTCUSDT", "data": [{"c": "100"}]}']
    )

    monkeypatch.setattr(
        "avin.gateway.bybit.transport.channel.websockets.connect",
        lambda url: sock,
    )

    ch = BybitChannel(
        name="public-spot",
        tag="spot",
        url="wss://example.test",
        on_message=lambda tag, msg: received.append((tag, msg)),
        api_key=None,
        api_secret=None,
        batch_size=2,
    )

    # Предварительная подписка до старта (дубликат отфильтруется)
    await ch.subscribe(["t1", "t2", "t3", "t1"])
    ch.start()
    ch.start()  # повторный start — no-op

    await asyncio.wait_for(ch._ready.wait(), timeout=1.0)
    await asyncio.sleep(0)

    assert len(received) == 1
    # 3 топика при batch_size=2 отправились двумя пакетами
    assert len(sock.sent) == 2

    # Активная подписка и отписка при открытом сокете
    await ch.subscribe(["t4"])
    await ch.subscribe(["t4"])  # уже подписан — не отправляем
    await ch.unsubscribe(["t1", "nonexistent"])
    await ch.unsubscribe(["nonexistent"])
    assert len(sock.sent) == 4

    await ch.stop()
    assert sock.closed is True
