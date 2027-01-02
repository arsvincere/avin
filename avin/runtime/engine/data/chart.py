# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘


from avin.core.bus import Bus
from avin.core.msg import AvinInfo
from avin.core.types import unpack_types
from avin.domain.chart.chart import BarAddResult, Chart
from avin.domain.chrono.time import Time
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.command.asset import BackfillBars, ChartCommand, LoadChart
from avin.domain.command.port import SubBars
from avin.domain.event.asset import (
    BarEvent,
    ChartBackfilled,
    ChartLoaded,
    ChartNewBar,
    ChartUpdBar,
)
from avin.domain.instrument.instrument_id import InstrumentId
from avin.runtime.kernel.spawner import Spawner
from avin.runtime.state.facade import State


class ChartHandler:
    def __init__(
        self,
        bus: Bus,
        state: State,
        spawn: Spawner,
    ) -> None:
        self._bus = bus
        self._state = state
        self._spawn = spawn

        self._inflight: set[tuple[InstrumentId, TimeFrame]] = set()

        self._register_bus()

    def shutdown(self) -> None:
        # commands
        commands = unpack_types(ChartCommand)
        for cmd in commands:
            self._bus.unregister(cmd)

        # dto
        self._bus.unregister(BarEvent)

    def _register_bus(self) -> None:
        # commands
        self._bus.register(LoadChart, self._on_load_chart)
        self._bus.register(BackfillBars, self._on_backfill)
        self._bus.check_group(ChartCommand)

        # dto
        self._bus.register(BarEvent, self._on_bar_dto)

    def _on_load_chart(self, cmd: LoadChart) -> None:
        self._spawn(self._load_chart(cmd.iid, cmd.tf, cmd.bars_count))

    def _on_backfill(self, cmd: BackfillBars) -> None:
        self._spawn(self._backfill(cmd.iid, cmd.tf, cmd.bars_count))

    def _on_bar_dto(self, dto: BarEvent) -> None:
        chart = self._state.asset.chart(dto.iid, dto.tf)
        assert chart is not None

        result = chart.add(dto.bar)
        match result:
            case BarAddResult.NEW:
                self._bus.publish(ChartNewBar(chart, dto.bar))
            case BarAddResult.UPDATED:
                self._bus.publish(ChartUpdBar(chart, dto.bar))
            case BarAddResult.IGNORED:
                pass

    async def _load_chart(
        self, iid: InstrumentId, tf: TimeFrame, bars_count: int
    ) -> None:
        key = (iid, tf)
        if key in self._inflight:
            return

        asset = self._state.asset.require(iid)
        existing = asset.chart(tf)
        if existing is not None:
            self._bus.publish(ChartLoaded(existing))
            self._bus.send(AvinInfo(f"{existing} loaded"))
            return

        self._inflight.add(key)
        chart = Chart(iid, tf)
        asset.set_chart(chart)

        self._bus.send(SubBars(iid, tf))

        history_port = self._state.port.history_port(iid.provider)
        end = Time.now()
        begin = Time(end.ts - bars_count * tf.nanos)
        time_range = TimeRange(begin, end)
        bars = await history_port.fetch_bars(iid.symbol, tf, time_range)
        chart.backfill(bars)

        self._inflight.discard(key)
        self._bus.publish(ChartLoaded(chart))
        self._bus.send(AvinInfo(f"{chart} loaded"))

    async def _backfill(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        bars_count: int,
    ) -> None:
        key = (iid, tf)
        if key in self._inflight:
            return

        self._inflight.add(key)

        chart = self._state.asset.chart(iid, tf)
        assert chart is not None

        history_port = self._state.port.history_port(iid.provider)
        end = chart.first.time  # type: ignore
        begin = Time(end.ts - bars_count * tf.nanos)
        time_range = TimeRange(begin, end)
        bars = await history_port.fetch_bars(iid.symbol, tf, time_range)
        added = chart.backfill(bars)

        self._inflight.discard(key)
        self._bus.publish(ChartBackfilled(chart, added))
        self._bus.send(AvinInfo(f"{chart} backfilled"))
