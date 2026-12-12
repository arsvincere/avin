# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Sequence

import pytest
from avin.gateway.bybit.error import BybitWsError
from avin.gateway.bybit.transport.channel import BybitChannel
from avin.gateway.bybit.transport.ws import BybitWs


class _FakeChannel:
    def __init__(self, name: str, batch_size: int) -> None:
        self.name = name
        self.batch_size = batch_size
        self.started = False
        self.stopped = False
        self.sub_calls: list[list[str]] = []
        self.unsub_calls: list[list[str]] = []

    def start(self) -> None:
        self.started = True

    async def stop(self) -> None:
        self.stopped = True

    async def subscribe(self, topics: Sequence[str]) -> None:
        self.sub_calls.append(list(topics))

    async def unsubscribe(self, topics: Sequence[str]) -> None:
        self.unsub_calls.append(list(topics))


async def test_bybit_ws_public_and_private_routing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    created: dict[str, _FakeChannel] = {}

    def _channel_factory(
        name: str,
        tag: str,
        url: str,
        on_message: object,
        api_key: str | None,
        api_secret: str | None,
        batch_size: int = 100,
    ) -> BybitChannel:
        ch = _FakeChannel(name, batch_size)
        created[name] = ch
        return ch  # type: ignore[return-value]

    monkeypatch.setattr(
        "avin.gateway.bybit.transport.ws.BybitChannel", _channel_factory
    )

    ws = BybitWs(
        api_key="k",
        api_secret="s",
        on_public=lambda *_: None,
        on_private=lambda *_: None,
    )

    # Пустые списки и отписка от несуществующего канала — no-op
    await ws.subscribe_public("linear", [])
    await ws.unsubscribe_public("linear", ["kline.1.BTCUSDT"])
    await ws.unsubscribe_public("linear", [])
    await ws.subscribe_private([])
    await ws.unsubscribe_private(["order"])
    assert created == {}

    # Spot использует batch_size=10, linear — 100
    await ws.subscribe_public("spot", ["kline.1.BTCUSDT"])
    await ws.subscribe_public("linear", ["kline.60.BTCUSDT"])
    await ws.subscribe_public("linear", ["publicTrade.BTCUSDT"])

    assert created["public-spot"].batch_size == 10
    assert created["public-linear"].batch_size == 100
    assert created["public-linear"].sub_calls == [
        ["kline.60.BTCUSDT"],
        ["publicTrade.BTCUSDT"],
    ]

    await ws.unsubscribe_public("linear", ["kline.60.BTCUSDT"])
    assert created["public-linear"].unsub_calls == [["kline.60.BTCUSDT"]]

    with pytest.raises(BybitWsError, match="Unsupported public WS category"):
        await ws.subscribe_public("options", ["topic"])

    # Private channel
    await ws.subscribe_private(["order", "execution"])
    assert created["private"].started is True
    await ws.unsubscribe_private(["order"])
    assert created["private"].unsub_calls == [["order"]]

    await ws.close()
    assert created["public-spot"].stopped is True
    assert created["public-linear"].stopped is True
    assert created["private"].stopped is True
