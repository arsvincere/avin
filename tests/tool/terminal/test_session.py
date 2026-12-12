# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
from collections.abc import Coroutine
from typing import Any, cast

import pytest
from avin.core.bus import Bus
from avin.domain.command.chart import SelectTimeFrame
from avin.domain.command.instrument import SelectAsset, SelectWatchlist
from avin.domain.event.account import AccountChanged
from avin.domain.event.chart import ChartChanged
from avin.domain.event.instrument import AssetChanged, WatchlistChanged
from avin.domain.event.session import VenueChanged
from avin.domain.market.venue import Venue
from avin.domain.time.time import HOUR, Time
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.protocol import Gateway
from avin.runtime.context import Context
from avin.runtime.engine.data import DataEngine
from avin.runtime.state.facade import State
from avin.tool.terminal.session import TerminalSession
from avin.workspace.terminal.session import TerminalSessionData
from tests._factories.account import make_account, make_position
from tests._factories.instrument import (
    make_iid,
    make_perp_info,
    make_watchlist,
)
from tests._factories.market import make_bars
from tests._factories.order import make_market_order
from tests._fixtures.gateway import FakeGateway


def _setup_session(
    tmp_ctx: Context,
    data: TerminalSessionData,
    gw: FakeGateway,
    *,
    with_account: bool = True,
) -> tuple[
    TerminalSession,
    Bus,
    State,
    DataEngine,
    list[asyncio.Task[Any]],
    list[int],
]:
    bus = Bus()
    acc = make_account("Main") if with_account else None
    state = State(account=acc)
    tasks: list[asyncio.Task[Any]] = []
    flushes: list[int] = []

    def _spawn(coro: Coroutine[Any, Any, None]) -> None:
        tasks.append(asyncio.create_task(coro))

    data_engine = DataEngine(
        bus=bus,
        state=state,
        spawn=_spawn,
        gateway=cast(Gateway, gw),
    )
    session = TerminalSession.build(
        data=data,
        ctx=tmp_ctx,
        bus=bus,
        state=state,
        data_engine=data_engine,
        spawn=_spawn,
        flush=lambda: flushes.append(1),
    )
    return session, bus, state, data_engine, tasks, flushes


async def _drain(tasks: list[asyncio.Task[Any]]) -> None:
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)
        tasks.clear()


async def test_terminal_session_build_properties_and_activate(
    tmp_ctx: Context,
) -> None:
    btc = make_perp_info("BTCUSDT")
    eth = make_perp_info("ETHUSDT")
    wl = make_watchlist("crypto", [btc.iid, eth.iid])
    tmp_ctx.svc.watchlist.save(wl)

    gw = FakeGateway()
    gw.infos = {btc.iid: btc, eth.iid: eth}
    now = Time.now()
    t0 = TimeFrame.H1.begin_frame(Time(now.ts - 3 * HOUR))
    gw.bars = make_bars(3, start=t0, tf=TimeFrame.H1)

    # iid=None в данных сессии -> автоматически подставится первый
    # инструмент из watchlist
    raw_data = TerminalSessionData(
        name="scalp",
        venue=Venue.BYBIT,
        account="Main",
        watchlist="crypto",
        iid=None,
        tf=TimeFrame.H1,
        bars_count=3,
        tick_days=2,
    )
    session, bus, state, _, tasks, flushes = _setup_session(
        tmp_ctx, raw_data, gw
    )

    assert session.name == "scalp"
    assert session.venue is Venue.BYBIT
    assert session.watchlist is not None
    assert session.watchlist.name == "crypto"
    assert session.iid == btc.iid
    assert session.tf is TimeFrame.H1
    assert session.bars_count == 3
    assert session.tick_days == 2
    assert session.asset is None
    assert session.chart is None

    # Сеттеры и их валидация
    session.set_bars_count(100)
    assert session.bars_count == 100
    with pytest.raises(ValueError, match="Invalid 'bars_count'"):
        session.set_bars_count(0)

    session.set_tick_days(0)
    assert session.tick_days == 0
    with pytest.raises(ValueError, match="Invalid 'tick_days'"):
        session.set_tick_days(-1)

    # События при activate_current()
    wl_ev: list[WatchlistChanged] = []
    acc_ev: list[AccountChanged] = []
    asset_ev: list[AssetChanged] = []
    chart_ev: list[ChartChanged] = []
    bus.subscribe(WatchlistChanged, wl_ev.append)
    bus.subscribe(AccountChanged, acc_ev.append)
    bus.subscribe(AssetChanged, asset_ev.append)
    bus.subscribe(ChartChanged, chart_ev.append)

    session.activate_current()
    await _drain(tasks)

    assert len(wl_ev) == 1
    assert len(acc_ev) == 1
    assert len(asset_ev) == 1
    assert len(chart_ev) == 1
    assert len(flushes) == 2
    assert session.asset is not None
    assert session.chart is not None
    assert session.is_active_chart_event(chart_ev[0]) is True

    # Делегирование account, positions, orders и to_data()
    acc = state.account.require()
    pos = make_position(btc.iid)
    order = make_market_order(btc.iid)
    acc.set_position(pos)
    acc.set_order(order)

    assert session.account is acc
    assert session.positions == (pos,)
    assert session.orders == (order,)

    exported = session.to_data()
    assert exported.name == "scalp"
    assert exported.account == "Main"
    assert exported.watchlist == "crypto"
    assert exported.iid == btc.iid


async def test_terminal_session_commands_and_empty_watchlist(
    tmp_ctx: Context,
) -> None:
    btc = make_perp_info("BTCUSDT")
    eth = make_perp_info("ETHUSDT")
    wl_main = make_watchlist("main", [btc.iid, eth.iid])
    wl_empty = make_watchlist("empty", [])
    tmp_ctx.svc.watchlist.save(wl_main)
    tmp_ctx.svc.watchlist.save(wl_empty)

    gw = FakeGateway()
    gw.infos = {btc.iid: btc, eth.iid: eth}
    now = Time.now()
    gw.bars = make_bars(
        2,
        start=TimeFrame.H1.begin_frame(Time(now.ts - 2 * HOUR)),
        tf=TimeFrame.H1,
    )

    # Старт с пустой сессией (без watchlist и без iid)
    empty_data = TerminalSessionData(
        name="blank",
        venue=Venue.BYBIT,
        account=None,
        watchlist="missing_wl",
        iid=None,
        tf=TimeFrame.H1,
        bars_count=2,
        tick_days=1,
    )
    session, bus, _, _, tasks, _ = _setup_session(
        tmp_ctx, empty_data, gw, with_account=False
    )
    assert session.iid is None
    assert session.asset is None
    assert session.chart is None

    # activate_current с iid=None безопасно завершается
    session.activate_current()

    # SelectTimeFrame при iid=None обновляет tf без загрузки
    bus.send(SelectTimeFrame(TimeFrame.M5))
    assert session.tf is TimeFrame.M5

    # VenueChanged обновляет venue
    bus.publish(VenueChanged(Venue.TBANK))
    assert session.venue is Venue.TBANK

    # SelectWatchlist("main") загружает список и выбирает первый
    # инструмент (BTCUSDT)
    bus.send(SelectWatchlist("main"))
    await _drain(tasks)
    assert session.iid == btc.iid

    # Повторный выбор того же watchlist, asset или tf — no-op
    bus.send(SelectWatchlist("main"))
    bus.send(SelectAsset(btc.iid))
    bus.send(SelectTimeFrame(TimeFrame.M5))

    # Выбор второго инструмента (ETHUSDT) и другого таймфрейма (1H)
    bus.send(SelectAsset(eth.iid))
    await _drain(tasks)
    assert session.iid == eth.iid

    bus.send(SelectTimeFrame(TimeFrame.H1))
    await _drain(tasks)
    assert session.tf is TimeFrame.H1

    # Переключение обратно на уже закэшированные в State актив и график
    bus.send(SelectAsset(btc.iid))
    assert session.iid == btc.iid
    bus.send(SelectTimeFrame(TimeFrame.M5))
    assert session.tf is TimeFrame.M5

    # Если у кэшированного актива нет запрашиваемого
    # таймфрейма -> догружает только график
    bus.send(SelectTimeFrame(TimeFrame.H4))
    await _drain(tasks)
    assert session.tf is TimeFrame.H4

    # Переключение на пустой watchlist сбрасывает iid в None
    bus.send(SelectWatchlist("empty"))
    assert session.iid is None
    assert make_iid("BYBIT.PERPETUAL.BTCUSDT") != session.iid
