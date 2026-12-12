# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from avin.gateway.bybit.error import BybitWsError
from avin.gateway.bybit.transport.channel import BybitChannel

_WS_PUBLIC_URLS: dict[str, str] = {
    "spot": "wss://stream.bybit.com/v5/public/spot",
    "linear": "wss://stream.bybit.com/v5/public/linear",
    "inverse": "wss://stream.bybit.com/v5/public/inverse",
}
_WS_PRIVATE_URL = "wss://stream.bybit.com/v5/private"


class BybitWs:
    def __init__(
        self,
        api_key: str | None,
        api_secret: str | None,
        on_public: Callable[[str, dict[str, Any]], None],
        on_private: Callable[[str, dict[str, Any]], None],
    ) -> None:
        self._api_key = api_key
        self._api_secret = api_secret
        self._on_public = on_public
        self._on_private = on_private
        self._public_channels: dict[str, BybitChannel] = {}
        self._private_channel: BybitChannel | None = None

    async def close(self) -> None:
        for channel in self._public_channels.values():
            await channel.stop()
        self._public_channels.clear()

        if self._private_channel is not None:
            await self._private_channel.stop()
            self._private_channel = None

    async def subscribe_public(
        self,
        category: str,
        topics: Sequence[str],
    ) -> None:
        if not topics:
            return

        channel = self._get_or_start_public(category)
        await channel.subscribe(topics)

    async def unsubscribe_public(
        self,
        category: str,
        topics: Sequence[str],
    ) -> None:
        if not topics:
            return

        channel = self._public_channels.get(category)
        if channel is None:
            return

        await channel.unsubscribe(topics)

    async def subscribe_private(self, topics: Sequence[str]) -> None:
        if not topics:
            return

        if self._private_channel is None:
            self._private_channel = BybitChannel(
                name="private",
                tag="private",
                url=_WS_PRIVATE_URL,
                on_message=self._on_private,
                api_key=self._api_key,
                api_secret=self._api_secret,
            )
            self._private_channel.start()

        await self._private_channel.subscribe(topics)

    async def unsubscribe_private(self, topics: Sequence[str]) -> None:
        if not topics or self._private_channel is None:
            return

        await self._private_channel.unsubscribe(topics)

    def _get_or_start_public(self, category: str) -> BybitChannel:
        channel = self._public_channels.get(category)
        if channel is not None:
            return channel

        url = _WS_PUBLIC_URLS.get(category)
        if url is None:
            raise BybitWsError(
                f"Unsupported public WS category '{category}'",
                category,
            )

        batch_size = 10 if category == "spot" else 100
        channel = BybitChannel(
            name=f"public-{category}",
            tag=category,
            url=url,
            on_message=self._on_public,
            api_key=None,
            api_secret=None,
            batch_size=batch_size,
        )
        channel.start()
        self._public_channels[category] = channel

        return channel
