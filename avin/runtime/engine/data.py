# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable, Coroutine, Sequence
from typing import Any

from avin.core.bus import Bus
from avin.domain.asset.any import AnyAsset
from avin.domain.asset.perpetual import Perpetual
from avin.domain.asset.spot import Spot
from avin.domain.chart.chart import BarAddResult, Chart
from avin.domain.command.chart import BackFillBars
from avin.domain.command.market import SubBars, UnsubBars
from avin.domain.event.chart import (
    ChartBackFilled,
    ChartNewBar,
    ChartUpdBar,
)
from avin.domain.event.market import BarEvent
from avin.domain.instrument.category import Category
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.protocol import Gateway
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)

type Spawner = Callable[[Coroutine[Any, Any, None]], None]


class DataEngine:
    def __init__(
        self,
        bus: Bus,
        state: State,
        spawn: Spawner,
        gateway: Gateway | None,
    ) -> None:
        self._bus = bus
        self._state = state
        self._spawn = spawn
        self._gw = gateway
        self._subscriptions: set[tuple[InstrumentId, TimeFrame]] = set()
        self._inflight: dict[
            tuple[InstrumentId, TimeFrame], asyncio.Future[Chart]
        ] = {}

        self._register_handlers()

    def set_gateway(self, gateway: Gateway | None) -> None:
        self._gw = gateway

    def reset(self) -> None:
        self._subscriptions.clear()

        for future in self._inflight.values():
            if not future.done():
                future.cancel()

        self._inflight.clear()

    async def get_asset(self, iid: InstrumentId) -> AnyAsset:
        existing = self._state.asset.get(iid)
        if existing is not None:
            return existing

        gw = self._require_gw()
        info = await gw.fetch_info(iid)
        if info is None:
            raise LookupError(
                f"Instrument '{iid}' not found on {gw.provider}"
            )

        match info.category:
            case Category.SPOT:
                asset: AnyAsset = Spot(info)
            case Category.PERPETUAL:
                asset = Perpetual(info)
            case _:
                raise ValueError(
                    f"Unsupported asset category '{info.category}'"
                )

        self._state.asset.put(asset)

        return asset

    async def load_chart(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        bars_count: int,
    ) -> Chart:
        existing = self._state.asset.chart(iid, tf)
        if existing is not None and len(existing) >= bars_count:
            return existing

        key = (iid, tf)
        inflight = self._inflight.get(key)
        if inflight is not None:
            return await asyncio.shield(inflight)

        loop = asyncio.get_running_loop()
        future: asyncio.Future[Chart] = loop.create_future()
        self._inflight[key] = future

        try:
            chart = await self._fetch_chart(iid, tf, bars_count)
            if not future.done():
                future.set_result(chart)
            return chart
        except Exception as exc:
            if not future.done():
                future.set_exception(exc)
            raise
        finally:
            self._inflight.pop(key, None)

    async def subscribe(self, cmds: Sequence[SubBars]) -> None:
        gw = self._require_gw()
        pending = [
            cmd for cmd in cmds if cmd.key() not in self._subscriptions
        ]
        if not pending:
            return

        await gw.sub_bars(pending)
        for cmd in pending:
            self._subscriptions.add(cmd.key())

    async def unsubscribe(self, cmds: Sequence[UnsubBars]) -> None:
        active = [cmd for cmd in cmds if cmd.key() in self._subscriptions]
        if not active:
            return

        try:
            if self._gw is not None:
                await self._gw.unsub_bars(active)
        finally:
            for cmd in active:
                self._subscriptions.discard(cmd.key())

    async def backfill(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        bars_count: int,
    ) -> None:
        gw = self._require_gw()
        chart = self._state.asset.chart(iid, tf)
        if chart is None:
            return

        end = chart.first.t if chart.first is not None else Time.now()
        begin = Time(end.ts - tf.nanos * bars_count)
        bars = await gw.fetch_bars(iid, tf, TimeRange(begin, end))
        if not bars:
            return

        chart.backfill(bars)
        self._bus.publish(ChartBackFilled(chart, bars))

    def on_asset_evicted(self, iid: InstrumentId, asset: AnyAsset) -> None:
        stale_cmds = [
            UnsubBars(iid, tf)
            for tf in asset.charts
            if (iid, tf) in self._subscriptions
        ]
        if stale_cmds:
            self._spawn(self.unsubscribe(stale_cmds))

    def _require_gw(self) -> Gateway:
        if self._gw is None:
            raise RuntimeError("Gateway is not connected")

        return self._gw

    def _register_handlers(self) -> None:
        self._bus.register(SubBars, self._on_subscribe_bars)
        self._bus.register(UnsubBars, self._on_unsubscribe_bars)
        self._bus.register(BackFillBars, self._on_backfill_bars)
        self._bus.register(BarEvent, self._on_bar_event)

    def _on_subscribe_bars(self, cmd: SubBars) -> None:
        self._spawn(self.subscribe((cmd,)))

    def _on_unsubscribe_bars(self, cmd: UnsubBars) -> None:
        self._spawn(self.unsubscribe((cmd,)))

    def _on_backfill_bars(self, cmd: BackFillBars) -> None:
        self._spawn(self.backfill(cmd.iid, cmd.tf, cmd.bars_count))

    def _on_bar_event(self, event: BarEvent) -> None:
        if self._gw is None:
            return

        iid = event.iid
        tf = event.tf
        key = (iid, tf)

        if key not in self._subscriptions:
            log.warning(
                f"Received bar for unsubscribed {iid} ({tf}), unsubscribing"
            )
            self._spawn(self._gw.unsub_bars((UnsubBars(iid, tf),)))
            return

        chart = self._state.asset.chart(iid, tf)
        if chart is None:
            log.warning(
                f"Subscribed chart {iid} ({tf}) missing in state, "
                "dropping subscription"
            )
            self._spawn(self.unsubscribe((UnsubBars(iid, tf),)))
            return

        match chart.add(event.bar):
            case BarAddResult.NEW:
                self._bus.publish(ChartNewBar(chart, event.bar))
            case BarAddResult.UPDATED:
                self._bus.publish(ChartUpdBar(chart, event.bar))
            case BarAddResult.IGNORED:
                pass

    async def _fetch_chart(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        bars_count: int,
    ) -> Chart:
        gw = self._require_gw()
        asset = await self.get_asset(iid)
        now = Time.now()
        begin = Time(now.ts - tf.nanos * bars_count)
        bars = await gw.fetch_bars(iid, tf, TimeRange(begin, now))

        chart = Chart(iid, tf, bars)
        asset.set_chart(chart)

        return chart
