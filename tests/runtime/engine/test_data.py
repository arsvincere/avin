# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
from collections.abc import Coroutine
from typing import Any, cast

import pytest
from avin.core.bus import Bus
from avin.domain.asset.perpetual import Perpetual
from avin.domain.asset.spot import Spot
from avin.domain.command.chart import BackFillBars
from avin.domain.command.stream import SubBars, UnsubBars
from avin.domain.event.chart import (
    ChartBackFilled,
    ChartNewBar,
    ChartUpdBar,
)
from avin.domain.event.dto import BarDto
from avin.domain.time.time import HOUR, Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.protocol import Gateway
from avin.runtime.engine.data import DataEngine
from avin.runtime.state.facade import State
from tests._factories.instrument import (
    make_perp_info,
    make_share_info,
    make_spot_info,
    make_symbol,
)
from tests._factories.market import make_bar, make_bars
from tests._fixtures.gateway import FakeGateway


def _make_engine(
    gw: FakeGateway | None = None,
) -> tuple[DataEngine, Bus, State, list[asyncio.Task[Any]]]:
    bus = Bus()
    state = State()
    tasks: list[asyncio.Task[Any]] = []

    def _spawn(coro: Coroutine[Any, Any, None]) -> None:
        tasks.append(asyncio.create_task(coro))

    engine = DataEngine(
        bus=bus,
        state=state,
        spawn=_spawn,
        gateway=cast(Gateway | None, gw),
    )
    return engine, bus, state, tasks


async def _drain(tasks: list[asyncio.Task[Any]]) -> None:
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)
        tasks.clear()


async def test_data_engine_get_asset_types_and_errors() -> None:
    engine_no_gw, _, _, _ = _make_engine(None)
    with pytest.raises(RuntimeError, match="Gateway is not connected"):
        await engine_no_gw.get_asset(make_symbol("BYBIT.PERPETUAL.BTCUSDT"))

    gw = FakeGateway()
    perp_info = make_perp_info("BTCUSDT")
    spot_info = make_spot_info("ETHUSDT")
    share_info = make_share_info("SBER")
    gw.infos = {
        perp_info.symbol: perp_info,
        spot_info.symbol: spot_info,
        share_info.symbol: share_info,
    }

    engine, _, state, _ = _make_engine(gw)

    perp = await engine.get_asset(perp_info.symbol)
    assert isinstance(perp, Perpetual)
    # Повторный вызов берёт из кэша State
    assert await engine.get_asset(perp_info.symbol) is perp

    spot = await engine.get_asset(spot_info.symbol)
    assert isinstance(spot, Spot)

    with pytest.raises(LookupError, match="not found"):
        await engine.get_asset(make_symbol("BYBIT.PERPETUAL.UNKNOWN"))

    with pytest.raises(ValueError, match="Unsupported asset category"):
        await engine.get_asset(share_info.symbol)

    assert len(state.asset) == 2


async def test_data_engine_load_chart_deduplication_and_cache() -> None:
    gw = FakeGateway()
    perp_info = make_perp_info("BTCUSDT")
    gw.infos[perp_info.symbol] = perp_info

    now = Time.now()
    t0 = TimeFrame.H1.begin_frame(Time(now.ts - 3 * HOUR))
    bars = make_bars(3, start=t0, tf=TimeFrame.H1)
    fetch_calls = 0

    async def _slow_fetch(
        symbol: Any, tf: TimeFrame, time_range: TimeRange
    ) -> list[Any]:
        nonlocal fetch_calls
        fetch_calls += 1
        await asyncio.sleep(0.01)
        return bars

    gw.fetch_bars = _slow_fetch  # type: ignore[method-assign]
    engine, _, _, _ = _make_engine(gw)

    # Два параллельных запроса на один (symbol, tf)
    # дедуплицируются через _inflight
    c1, c2 = await asyncio.gather(
        engine.load_chart(perp_info.symbol, TimeFrame.H1, 3),
        engine.load_chart(perp_info.symbol, TimeFrame.H1, 3),
    )
    assert c1 is c2
    assert fetch_calls == 1
    assert c1.bars == bars

    # Повторный вызов с bars_count <= len(chart) берёт из кэша без запроса
    c3 = await engine.load_chart(perp_info.symbol, TimeFrame.H1, 2)
    assert c3 is c1
    assert fetch_calls == 1

    # Ошибка при загрузке очищает _inflight и пробрасывает исключение
    async def _fail_fetch(
        symbol: Any, tf: TimeFrame, time_range: TimeRange
    ) -> list[Any]:
        await asyncio.sleep(0.01)
        raise RuntimeError("Network fail")

    gw.fetch_bars = _fail_fetch  # type: ignore[method-assign]
    r1, r2 = await asyncio.gather(
        engine.load_chart(perp_info.symbol, TimeFrame.M5, 10),
        engine.load_chart(perp_info.symbol, TimeFrame.M5, 10),
        return_exceptions=True,
    )
    assert isinstance(r1, RuntimeError)
    assert isinstance(r2, RuntimeError)
    assert engine._inflight == {}


async def test_data_engine_subscriptions_bus_commands_and_eviction() -> None:
    gw = FakeGateway()
    perp_info = make_perp_info("BTCUSDT")
    gw.infos[perp_info.symbol] = perp_info

    now = Time.now()
    t0 = TimeFrame.H1.begin_frame(Time(now.ts - 2 * HOUR))
    bars = make_bars(2, start=t0, tf=TimeFrame.H1)
    gw.bars = bars

    engine, bus, state, tasks = _make_engine(gw)
    chart = await engine.load_chart(perp_info.symbol, TimeFrame.H1, 2)

    # Подписка через команду в Bus (повторная игнорируется)
    bus.send(SubBars(perp_info.symbol, TimeFrame.H1))
    await _drain(tasks)
    bus.send(SubBars(perp_info.symbol, TimeFrame.H1))
    await _drain(tasks)
    assert len(gw.sub_bars_calls) == 1

    # Отписка через Bus (повторная игнорируется)
    bus.send(UnsubBars(perp_info.symbol, TimeFrame.H1))
    await _drain(tasks)
    bus.send(UnsubBars(perp_info.symbol, TimeFrame.H1))
    await _drain(tasks)
    assert len(gw.unsub_bars_calls) == 1

    # Вытеснение актива отписывает его активные графики
    await engine.subscribe([SubBars(perp_info.symbol, TimeFrame.H1)])
    asset = state.asset.require(perp_info.symbol)
    engine.on_asset_evicted(perp_info.symbol, asset)
    await _drain(tasks)
    assert len(gw.unsub_bars_calls) == 2

    # reset отменяет inflight futures и очищает подписки
    await engine.subscribe([SubBars(perp_info.symbol, TimeFrame.H1)])
    loop = asyncio.get_running_loop()
    fut = loop.create_future()
    engine._inflight[(perp_info.symbol, TimeFrame.M15)] = fut
    engine.reset()
    assert fut.cancelled() is True
    assert engine._subscriptions == set()

    # Отписка без подключённого gateway очищает локальный сет без ошибки
    engine.set_gateway(None)
    engine._subscriptions.add((perp_info.symbol, TimeFrame.H1))
    await engine.unsubscribe([UnsubBars(perp_info.symbol, TimeFrame.H1)])
    assert engine._subscriptions == set()
    assert chart is not None


async def test_data_engine_backfill_and_bar_events() -> None:
    gw = FakeGateway()
    perp_info = make_perp_info("BTCUSDT")
    gw.infos[perp_info.symbol] = perp_info

    t1 = Time.from_str("2026-01-01 01:00:00")
    t2 = Time.from_str("2026-01-01 02:00:00")
    t3 = Time.from_str("2026-01-01 03:00:00")
    t0 = Time.from_str("2026-01-01 00:00:00")

    asset = Perpetual(perp_info)
    engine, bus, state, tasks = _make_engine(gw)

    new_events: list[ChartNewBar] = []
    upd_events: list[ChartUpdBar] = []
    bf_events: list[ChartBackFilled] = []
    bus.subscribe(ChartNewBar, new_events.append)
    bus.subscribe(ChartUpdBar, upd_events.append)
    bus.subscribe(ChartBackFilled, bf_events.append)

    # Backfill для отсутствующего графика — no-op
    bus.send(BackFillBars(perp_info.symbol, TimeFrame.H1, 5))
    await _drain(tasks)
    assert bf_events == []

    # Кладём актив с графиком [t1, t2] в state
    from tests._factories.market import make_chart

    chart = make_chart(
        [make_bar(t1), make_bar(t2)], symbol=perp_info.symbol, tf=TimeFrame.H1
    )
    asset.set_chart(chart)
    state.asset.put(asset)

    # Backfill пустой ответ -> без события
    gw.bars = []
    await engine.backfill(perp_info.symbol, TimeFrame.H1, 1)
    assert bf_events == []

    # Backfill с баром t0
    gw.bars = [make_bar(t0)]
    bus.send(BackFillBars(perp_info.symbol, TimeFrame.H1, 1))
    await _drain(tasks)
    assert len(bf_events) == 1
    assert [b.t for b in chart.bars] == [t0, t1, t2]

    # BarEvent для неподписанного графика -> авто-отписка
    bus.send(BarDto(perp_info.symbol, TimeFrame.H1, make_bar(t3)))
    await _drain(tasks)
    assert len(gw.unsub_bars_calls) == 1

    # BarEvent NEW, UPDATED и IGNORED для подписанного графика
    await engine.subscribe([SubBars(perp_info.symbol, TimeFrame.H1)])
    b3_new = make_bar(t3, c=105.0)
    b3_upd = make_bar(t3, c=108.0)

    bus.send(BarDto(perp_info.symbol, TimeFrame.H1, b3_new))
    bus.send(BarDto(perp_info.symbol, TimeFrame.H1, b3_upd))
    bus.send(BarDto(perp_info.symbol, TimeFrame.H1, make_bar(t1)))
    assert len(new_events) == 1
    assert len(upd_events) == 1

    # BarEvent, когда подписка есть, но график
    # пропал из state -> drop subscription
    state.clear()
    bus.send(BarDto(perp_info.symbol, TimeFrame.H1, make_bar(t3)))
    await _drain(tasks)
    assert (perp_info.symbol, TimeFrame.H1) not in engine._subscriptions

    # BarEvent при gw=None игнорируется
    engine.set_gateway(None)
    bus.send(BarDto(perp_info.symbol, TimeFrame.H1, make_bar(t3)))
