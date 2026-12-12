# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Callable

from avin.core.bus import Bus
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.asset.any import AnyAsset
from avin.domain.chart.chart import Chart
from avin.domain.command.chart import SelectTimeFrame
from avin.domain.command.instrument import SelectAsset, SelectWatchlist
from avin.domain.command.market import SubBars
from avin.domain.event.account import AccountChanged
from avin.domain.event.chart import ChartChanged, ChartEvent
from avin.domain.event.instrument import AssetChanged, WatchlistChanged
from avin.domain.event.session import VenueChanged
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.watchlist import Watchlist
from avin.domain.market.venue import Venue
from avin.domain.order.order import AnyOrder
from avin.domain.time.timeframe import TimeFrame
from avin.runtime.context import Context
from avin.runtime.engine.data import DataEngine, Spawner
from avin.runtime.state.facade import State
from avin.workspace.terminal.session import TerminalSessionData


class TerminalSession:
    def __init__(
        self,
        *,
        data: TerminalSessionData,
        watchlist: Watchlist | None,
        ctx: Context,
        bus: Bus,
        state: State,
        data_engine: DataEngine,
        spawn: Spawner,
        flush: Callable[[], None],
    ) -> None:
        self._name: str = data.name
        self._venue: Venue | None = data.venue
        self._watchlist: Watchlist | None = watchlist
        self._iid: InstrumentId | None = data.iid
        self._tf: TimeFrame = data.tf
        self._bars_count: int = data.bars_count
        self._tick_days: int = data.tick_days

        self._ctx: Context = ctx
        self._bus: Bus = bus
        self._state: State = state
        self._data_engine: DataEngine = data_engine
        self._spawn: Spawner = spawn
        self._flush: Callable[[], None] = flush

        self._register_handlers()

    @classmethod
    def build(
        cls,
        *,
        data: TerminalSessionData,
        ctx: Context,
        bus: Bus,
        state: State,
        data_engine: DataEngine,
        spawn: Spawner,
        flush: Callable[[], None],
    ) -> TerminalSession:
        wl: Watchlist | None = None
        if data.watchlist is not None and ctx.svc.watchlist.is_exist(
            data.watchlist
        ):
            wl = ctx.svc.watchlist.load(data.watchlist)

        iid = data.iid
        if iid is None and wl is not None and not wl.is_empty:
            iid = wl[0]

        adjusted = TerminalSessionData(
            name=data.name,
            venue=data.venue,
            account=data.account,
            watchlist=wl.name if wl is not None else None,
            iid=iid,
            tf=data.tf,
            bars_count=data.bars_count,
            tick_days=data.tick_days,
        )

        return cls(
            data=adjusted,
            watchlist=wl,
            ctx=ctx,
            bus=bus,
            state=state,
            data_engine=data_engine,
            spawn=spawn,
            flush=flush,
        )

    @property
    def name(self) -> str:
        return self._name

    @property
    def venue(self) -> Venue | None:
        return self._venue

    @property
    def watchlist(self) -> Watchlist | None:
        return self._watchlist

    @property
    def iid(self) -> InstrumentId | None:
        return self._iid

    @property
    def tf(self) -> TimeFrame:
        return self._tf

    @property
    def bars_count(self) -> int:
        return self._bars_count

    @property
    def tick_days(self) -> int:
        return self._tick_days

    @property
    def asset(self) -> AnyAsset | None:
        if self._iid is None:
            return None

        return self._state.asset.get(self._iid)

    @property
    def chart(self) -> Chart | None:
        if self._iid is None:
            return None

        return self._state.asset.chart(self._iid, self._tf)

    @property
    def account(self) -> Account | None:
        return self._state.account.current

    @property
    def positions(self) -> tuple[Position, ...]:
        return self._state.account.positions()

    @property
    def orders(self) -> tuple[AnyOrder, ...]:
        return self._state.account.orders()

    def set_bars_count(self, count: int) -> None:
        if count < 1:
            raise ValueError(
                f"Invalid 'bars_count': expected >= 1, got {count}"
            )

        self._bars_count = count

    def set_tick_days(self, days: int) -> None:
        if days < 0:
            raise ValueError(
                f"Invalid 'tick_days': expected >= 0, got {days}"
            )

        self._tick_days = days

    def activate_current(self) -> None:
        if self._watchlist is not None:
            self._bus.publish(WatchlistChanged(self._watchlist))

        acc = self._state.account.current
        if acc is not None:
            self._bus.publish(AccountChanged(acc))

        if self._iid is None:
            return

        self._spawn(self._activate_asset(self._iid, self._tf))

    def is_active_chart_event(self, event: ChartEvent) -> bool:
        chart = event.chart
        return chart.iid == self._iid and chart.tf is self._tf

    def to_data(self) -> TerminalSessionData:
        acc = self._state.account.current
        return TerminalSessionData(
            name=self._name,
            venue=self._venue,
            account=acc.name if acc is not None else None,
            watchlist=(
                self._watchlist.name if self._watchlist is not None else None
            ),
            iid=self._iid,
            tf=self._tf,
            bars_count=self._bars_count,
            tick_days=self._tick_days,
        )

    def _register_handlers(self) -> None:
        self._bus.register(SelectWatchlist, self._on_select_watchlist)
        self._bus.register(SelectAsset, self._on_select_asset)
        self._bus.register(SelectTimeFrame, self._on_select_timeframe)
        self._bus.subscribe(VenueChanged, self._on_venue_changed)

    def _on_venue_changed(self, event: VenueChanged) -> None:
        self._venue = event.venue

    def _on_select_watchlist(self, cmd: SelectWatchlist) -> None:
        if self._watchlist is not None and cmd.name == self._watchlist.name:
            return

        wl = self._ctx.svc.watchlist.load(cmd.name)
        self._watchlist = wl
        self._bus.publish(WatchlistChanged(wl))

        if wl.is_empty:
            self._iid = None
            return

        first_iid = wl[0]
        if first_iid != self._iid:
            self._on_select_asset(SelectAsset(first_iid))

    def _on_select_asset(self, cmd: SelectAsset) -> None:
        if cmd.iid == self._iid:
            return

        self._iid = cmd.iid
        existing_asset = self._state.asset.get(cmd.iid)
        if existing_asset is not None:
            self._bus.publish(AssetChanged(existing_asset))
            existing_chart = self._state.asset.chart(cmd.iid, self._tf)
            if existing_chart is not None:
                self._bus.publish(ChartChanged(existing_chart))
                return

            self._spawn(self._activate_chart(cmd.iid, self._tf))
            return

        self._spawn(self._activate_asset(cmd.iid, self._tf))

    def _on_select_timeframe(self, cmd: SelectTimeFrame) -> None:
        if cmd.tf is self._tf:
            return

        self._tf = cmd.tf
        if self._iid is None:
            return

        existing = self._state.asset.chart(self._iid, cmd.tf)
        if existing is not None:
            self._bus.publish(ChartChanged(existing))
            return

        self._spawn(self._activate_chart(self._iid, cmd.tf))

    async def _activate_asset(self, iid: InstrumentId, tf: TimeFrame) -> None:
        asset = await self._data_engine.get_asset(iid)
        if iid == self._iid:
            self._bus.publish(AssetChanged(asset))
            self._flush()

        await self._activate_chart(iid, tf)

    async def _activate_chart(self, iid: InstrumentId, tf: TimeFrame) -> None:
        chart = await self._data_engine.load_chart(iid, tf, self._bars_count)
        if iid == self._iid and tf is self._tf:
            self._bus.publish(ChartChanged(chart))
            self._flush()

        await self._data_engine.subscribe((SubBars(iid, tf),))
