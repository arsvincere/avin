# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

from avin.core.bus import Bus
from avin.core.types import unpack_types
from avin.domain.account.account import Account
from avin.domain.command.asset import (
    AssetCommand,
    LoadAsset,
)
from avin.domain.event.asset import AssetLoaded
from avin.gateway.protocol import Gateway
from avin.runtime.context import Context
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)

type Connection = tuple[Gateway, tuple[Account, ...]]


class AssetHandler:
    def __init__(
        self,
        ctx: Context,
        bus: Bus,
        state: State,
    ) -> None:
        self._ctx = ctx
        self._bus = bus
        self._state = state

        self._register_handlers()

    async def shutdown(self) -> None:
        commands = unpack_types(AssetCommand)
        for cmd in commands:
            self._bus.unregister(cmd)

    def _register_handlers(self) -> None:
        self._bus.register(LoadAsset, self._on_load_asset)
        self._bus.check_group(AssetCommand)

    def _on_load_asset(self, cmd: LoadAsset) -> None:
        log.debug(f"AssetHandler: {cmd}")
        asset = self._state.asset.get(cmd.iid)
        if asset is None:
            asset = self._ctx.svc.assets.asset(cmd.iid, make_loader=False)

        self._bus.publish(AssetLoaded(asset))
