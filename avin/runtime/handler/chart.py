# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘


from avin.core.bus import Bus
from avin.core.types import unpack_types
from avin.domain.chart.chart import Chart
from avin.domain.command.asset import BackfillBars, ChartCommand, LoadChart
from avin.domain.command.venue import SubBars
from avin.domain.event.asset import ChartBackfilled, ChartLoaded
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.runtime.context import Context
from avin.runtime.kernel.spawner import Spawner
from avin.runtime.state.facade import State


class ChartHandler:
    def __init__(
        self, ctx: Context, bus: Bus, state: State, spawn: Spawner
    ) -> None:
        self._ctx = ctx
        self._bus = bus
        self._state = state
        self._spawn = spawn

        self._inflight: set[tuple[InstrumentId, TimeFrame]] = set()

        self._register_handlers()

    def shutdown(self) -> None:
        commands = unpack_types(ChartCommand)
        for cmd in commands:
            self._bus.unregister(cmd)

    def _register_handlers(self) -> None:
        self._bus.register(LoadChart, self._on_load_chart)
        self._bus.register(BackfillBars, self._on_backfill)

    def _on_load_chart(self, cmd: LoadChart) -> None:
        self._spawn(self._load_chart(cmd.iid, cmd.tf, cmd.bars_count))

    def _on_backfill(self, cmd: BackfillBars) -> None:
        self._spawn(self._backfill(cmd.iid, cmd.tf, cmd.bars_count))

    async def _load_chart(
        self, iid: InstrumentId, tf: TimeFrame, bars_count: int
    ) -> None:
        asset = self._state.asset.require(iid)
        existing = asset.chart(tf)
        if existing is not None and len(existing) >= bars_count:
            self._bus.publish(ChartLoaded(existing))
            return

        key = (iid, tf)
        if key in self._inflight:
            return

        chart = Chart(iid, tf)
        asset.set_chart(chart)
        self._inflight.add(key)

        stream_gate = self._state.venue.stream_gate(iid.provider)
        subscription = SubBars(iid, tf)
        await stream_gate.sub_bars([subscription])
        self._state.subscription.put(subscription)

        history_gate = self._state.venue.history_gate(iid.provider)
        end = Time.now()
        begin = Time(end.ts - bars_count * tf.nanos)
        time_range = TimeRange(begin, end)
        bars = await history_gate.fetch_bars(iid.symbol, tf, time_range)
        for bar in bars:
            chart.add(bar)

        self._inflight.discard(key)
        self._bus.publish(ChartLoaded(chart))

    async def _backfill(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        bars_count: int,
    ) -> None:
        chart = self._state.asset.chart(iid, tf)
        assert chart is not None

        history_gate = self._state.venue.history_gate(iid.provider)
        end = chart.first.t  # type: ignore
        begin = Time(end.ts - bars_count * tf.nanos)
        time_range = TimeRange(begin, end)
        bars = await history_gate.fetch_bars(iid.symbol, tf, time_range)
        chart.backfill(bars)

        self._bus.publish(ChartBackfilled(chart, bars))
