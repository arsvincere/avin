# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
from collections.abc import Coroutine
from typing import Any, cast

import pytest
from avin.core.bus import Bus
from avin.core.id import Id
from avin.domain.command.account import (
    SelectAccount,
    SyncAccount,
    SyncBalances,
    SyncOrders,
    SyncPositions,
)
from avin.domain.command.order import (
    AmendOrder,
    CancelAllOrders,
    CancelOrder,
    CancelOrders,
    PostOrder,
)
from avin.domain.command.position import CloseAllPositions, ClosePosition
from avin.domain.event.account import (
    AccountSynced,
    BalancesSynced,
    OrdersSynced,
    PositionsSynced,
)
from avin.domain.event.order import (
    FillEvent,
    OrderAmended,
    OrderCanceled,
    OrderFilled,
    OrderPosted,
    OrderRejected,
)
from avin.domain.event.position import (
    PositionClosed,
    PositionOpened,
    PositionUpdated,
)
from avin.domain.market.amount import Amount
from avin.domain.market.currency import Currency
from avin.domain.market.direction import Direction
from avin.domain.market.money import Money
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.order_status import OrderStatus
from avin.gateway.protocol import ExecGate
from avin.runtime.engine.exec import ExecEngine
from avin.runtime.state.facade import State
from tests._factories.account import make_account, make_position
from tests._factories.instrument import make_symbol
from tests._factories.order import (
    make_fill,
    make_limit_order,
    make_market_order,
    make_stop_limit_order,
    make_stop_order,
)
from tests._fixtures.gateway import FakeGateway


def _make_exec_engine(
    gw: FakeGateway | None = None,
    *,
    with_account: bool = True,
) -> tuple[ExecEngine, Bus, State, list[asyncio.Task[Any]]]:
    bus = Bus()
    acc = make_account("Main") if with_account else None
    state = State(account=acc)
    tasks: list[asyncio.Task[Any]] = []

    def _spawn(coro: Coroutine[Any, Any, None]) -> None:
        tasks.append(asyncio.create_task(coro))

    engine = ExecEngine(
        bus=bus,
        state=state,
        spawn=_spawn,
        gateway=cast(ExecGate | None, gw),
    )
    return engine, bus, state, tasks


async def _drain(tasks: list[asyncio.Task[Any]]) -> None:
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)
        tasks.clear()


async def test_exec_engine_sync_commands_and_no_gw_noop() -> None:
    # Без gateway все sync-команды — безопасный no-op
    engine_no_gw, bus_no_gw, _, tasks_no_gw = _make_exec_engine(None)
    bus_no_gw.send(SyncAccount())
    bus_no_gw.send(SyncBalances())
    bus_no_gw.send(SyncOrders())
    bus_no_gw.send(SyncPositions())
    await _drain(tasks_no_gw)

    with pytest.raises(NotImplementedError):
        bus_no_gw.send(SelectAccount("Main"))

    with pytest.raises(RuntimeError, match="Gateway is not connected"):
        engine_no_gw._require_gw()

    # С gateway проверяем полную и частичные синхронизации
    gw = FakeGateway()
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    gw.balances = [Money(Amount(2500.0), Currency.USDT)]
    gw.open_orders = [make_limit_order(symbol)]
    gw.positions = [make_position(symbol, qty=1.0, avg_price=50000.0)]

    _, bus, state, tasks = _make_exec_engine(gw)
    acc_events: list[AccountSynced] = []
    bal_events: list[BalancesSynced] = []
    ord_events: list[OrdersSynced] = []
    pos_events: list[PositionsSynced] = []

    bus.subscribe(AccountSynced, acc_events.append)
    bus.subscribe(BalancesSynced, bal_events.append)
    bus.subscribe(OrdersSynced, ord_events.append)
    bus.subscribe(PositionsSynced, pos_events.append)

    bus.send(SyncAccount())
    await _drain(tasks)
    assert len(acc_events) == 1
    acc = state.account.require()
    assert acc.balance(Currency.USDT) == Money(Amount(2500.0), Currency.USDT)
    assert len(acc.orders) == 1
    assert len(acc.positions) == 1

    bus.send(SyncBalances())
    bus.send(SyncOrders())
    bus.send(SyncPositions())
    await _drain(tasks)
    assert len(bal_events) == 1
    assert len(ord_events) == 1
    assert len(pos_events) == 1


async def test_exec_engine_order_lifecycle_and_amend_variants() -> None:
    gw = FakeGateway()
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    engine, bus, state, tasks = _make_exec_engine(gw)
    acc = state.account.require()

    posted_ev: list[OrderPosted] = []
    amended_ev: list[OrderAmended] = []
    fill_ev: list[FillEvent] = []
    filled_ev: list[OrderFilled] = []
    canceled_ev: list[OrderCanceled] = []
    rejected_ev: list[OrderRejected] = []

    bus.subscribe(OrderPosted, posted_ev.append)
    bus.subscribe(OrderAmended, amended_ev.append)
    bus.subscribe(FillEvent, fill_ev.append)
    bus.subscribe(OrderFilled, filled_ev.append)
    bus.subscribe(OrderCanceled, canceled_ev.append)
    bus.subscribe(OrderRejected, rejected_ev.append)

    # 1. PostOrder -> OrderPosted -> OrderAmended (через повторный
    # OrderPosted от Bybit и прямой OrderAmended)
    lim = make_limit_order(symbol, qty=2.0, price=50000.0)
    bus.send(PostOrder(lim))
    await _drain(tasks)
    assert len(gw.posted_orders) == 1

    bus.send(OrderPosted(lim.id, ext_id="brk-1"))
    assert lim.status is OrderStatus.POSTED
    assert acc.order(lim.id) is lim
    assert len(posted_ev) == 1

    # Команда AmendOrder отправляется на биржу
    bus.send(
        AmendOrder(
            order=lim,
            qty=Quantity(3.0),
            price=Price(51000.0),
            stop_price=None,
            exec_price=None,
        )
    )
    await _drain(tasks)
    assert len(gw.amended_orders) == 1

    # Биржа присылает повторный OrderPosted с изменёнными полями
    bus.send(
        OrderPosted(
            lim.id,
            ext_id="brk-1",
            qty=Quantity(3.0),
            price=Price(51000.0),
        )
    )
    assert lim.qty == Quantity(3.0)
    assert lim.price == Price(51000.0)
    assert len(amended_ev) == 1

    # Прямое событие OrderAmended
    bus.send(
        OrderAmended(
            order_id=lim.id,
            qty=Quantity(4.0),
            price=Price(52000.0),
            stop_price=None,
        )
    )
    assert lim.qty == Quantity(4.0)
    assert lim.price == Price(52000.0)
    assert len(amended_ev) == 2

    # 2. Проверка _apply_amend для StopOrder и StopLimitOrder
    stp = make_stop_order(symbol, qty=1.0, stop_price=49000.0)
    stp.post("brk-stp")
    acc.set_order(stp)
    bus.send(
        OrderAmended(
            order_id=stp.id,
            qty=Quantity(2.0),
            price=None,
            stop_price=Price(48500.0),
        )
    )
    assert stp.qty == Quantity(2.0)
    assert stp.stop_price == Price(48500.0)

    sl = make_stop_limit_order(
        symbol, qty=1.0, stop_price=49000.0, exec_price=48900.0
    )
    sl.post("brk-sl")
    acc.set_order(sl)
    bus.send(
        OrderAmended(
            order_id=sl.id,
            qty=Quantity(1.5),
            price=Price(48800.0),
            stop_price=Price(48950.0),
        )
    )
    assert sl.qty == Quantity(1.5)
    assert sl.stop_price == Price(48950.0)
    assert sl.exec_price == Price(48800.0)

    # 3. Исполнение: FillEvent + OrderFilled
    fill = make_fill(lim.id, side=Side.BUY, price=52000.0, qty=4.0)
    bus.send(FillEvent(lim.id, fill))
    assert lim.status is OrderStatus.FILLED
    assert acc.order(lim.id) is None
    assert len(fill_ev) == 1

    # Если ордер уже удалён после FillEvent, последующий
    # OrderFilled не дублирует
    bus.send(OrderFilled(lim.id))
    assert len(filled_ev) == 0

    # Если OrderFilled пришёл раньше FillEvent для активного
    # ордера — удаляет его
    mkt = make_market_order(symbol, qty=1.0)
    mkt.post("brk-mkt")
    acc.set_order(mkt)
    bus.send(OrderFilled(mkt.id))
    assert acc.order(mkt.id) is None
    assert len(filled_ev) == 1

    # 4. Отмена и отклонение (CancelOrder, CancelOrders, CancelAllOrders,
    # OrderCanceled, OrderRejected)
    o1 = make_limit_order(symbol, qty=1.0, price=40000.0)
    o2 = make_limit_order("BYBIT.PERPETUAL.ETHUSDT", qty=1.0, price=2000.0)
    o1.post("brk-o1")
    o2.post("brk-o2")
    acc.set_order(o1)
    acc.set_order(o2)

    bus.send(CancelOrder(o1))
    bus.send(CancelOrders(symbol))
    bus.send(CancelAllOrders())
    await _drain(tasks)
    assert len(gw.canceled_orders) == 8

    bus.send(OrderCanceled(o1.id, reason="user"))
    assert o1.status is OrderStatus.CANCELED
    assert acc.order(o1.id) is None
    assert len(canceled_ev) == 1

    bus.send(OrderRejected(o2.id, reason="margin"))
    assert o2.status is OrderStatus.REJECTED
    assert acc.order(o2.id) is None
    assert len(rejected_ev) == 1


async def test_exec_engine_post_failure_desync_and_close_positions() -> None:
    gw = FakeGateway()
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    eth_symbol = make_symbol("BYBIT.PERPETUAL.ETHUSDT")
    engine, bus, state, tasks = _make_exec_engine(gw)

    rejected_ev: list[OrderRejected] = []
    pos_opened: list[PositionOpened] = []
    pos_updated: list[PositionUpdated] = []
    pos_closed: list[PositionClosed] = []

    bus.subscribe(OrderRejected, rejected_ev.append)
    bus.subscribe(PositionOpened, pos_opened.append)
    bus.subscribe(PositionUpdated, pos_updated.append)
    bus.subscribe(PositionClosed, pos_closed.append)

    # Ошибка при отправке ордера переводит его в REJECTED
    # и публикует OrderRejected
    async def _fail_post(cmd: PostOrder) -> None:
        raise RuntimeError("Exchange down")

    gw.post_order = _fail_post  # type: ignore[method-assign]
    bad_order = make_market_order(symbol)
    bus.send(PostOrder(bad_order))
    await _drain(tasks)
    assert bad_order.status is OrderStatus.REJECTED
    assert len(rejected_ev) == 1
    # Восстанавливаем post_order и проверяем события позиций
    # и закрытие позиций
    posted: list[PostOrder] = []

    async def _ok_post(cmd: PostOrder) -> None:
        posted.append(cmd)
        gw.post_order = _ok_post  # type: ignore[method-assign]
        pos1 = make_position(
            symbol, dir=Direction.LONG, qty=1.0, avg_price=50000.0
        )
        pos1_upd = make_position(
            symbol, dir=Direction.LONG, qty=2.0, avg_price=51000.0
        )
        pos2 = make_position(
            eth_symbol, dir=Direction.SHORT, qty=3.0, avg_price=3000.0
        )
        bus.send(PositionOpened(pos1))
        bus.send(
            PositionUpdated(pos1)
        )  # идентичная позиция — без повторного события
        bus.send(PositionUpdated(pos1_upd))
        bus.send(PositionOpened(pos2))
        assert len(pos_opened) == 2
        assert len(pos_updated) == 1
        # Закрытие несуществующей позиции — no-op
        bus.send(ClosePosition(make_symbol("BYBIT.PERPETUAL.SOLUSDT")))
        # Закрытие одной и всех позиций
        bus.send(ClosePosition(symbol))
        bus.send(CloseAllPositions())
        await _drain(tasks)
        assert len(posted) == 3
        assert posted[0].order.side is Side.SELL
        assert posted[0].order.reduce_only is True
        bus.send(PositionClosed(symbol))
        bus.send(PositionClosed(symbol))  # повторное закрытие — no-op
        assert len(pos_closed) == 1
        # Неизвестный order_id запускает _handle_desync -> sync()
        gw.balances = [Money(Amount(777.0), Currency.USDT)]
        unknown_id = Id.new()
        bus.send(OrderPosted(unknown_id, ext_id="ghost"))
        bus.send(
            OrderAmended(
                unknown_id, qty=Quantity(1.0), price=None, stop_price=None
            )
        )
        bus.send(FillEvent(unknown_id, make_fill(unknown_id)))
        bus.send(OrderCanceled(unknown_id, reason=None))
        bus.send(OrderRejected(unknown_id, reason="err"))
        await _drain(tasks)
        assert state.account.require().balance(Currency.USDT) == Money(
            Amount(777.0), Currency.USDT
        )
        engine.reset()
        assert engine._new_orders == {}
