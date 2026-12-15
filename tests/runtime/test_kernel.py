# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio

import pytest
from avin.domain.asset.perpetual import Perpetual
from avin.domain.command.account import SyncBalances
from avin.domain.command.venue import SelectVenue
from avin.domain.event.account import BalancesSynced
from avin.domain.event.position import PositionClosed
from avin.domain.event.venue import VenueChanged
from avin.domain.market.amount import Amount
from avin.domain.market.currency import Currency
from avin.domain.market.money import Money
from avin.domain.market.venue import Venue
from avin.runtime.context import Context
from avin.runtime.kernel.facade import Kernel
from tests._factories.account import make_account
from tests._factories.instrument import make_iid, make_perp_info
from tests._fixtures.gateway import FakeGateway


async def test_kernel_before_start_and_without_venue(
    tmp_ctx: Context,
) -> None:
    kernel = Kernel(tmp_ctx, venue=None)

    assert kernel.venue is None
    assert kernel.bus is not None
    assert kernel.state is not None
    assert kernel.data_engine is not None
    assert kernel.exec_engine is not None

    with pytest.raises(RuntimeError, match="Kernel is not started"):
        kernel.send_command(SyncBalances())

    # send_event до старта безопасно игнорируется
    kernel.send_event(PositionClosed(make_iid("BYBIT.PERPETUAL.BTCUSDT")))

    started = False

    def _mark_started() -> None:
        nonlocal started
        started = True

    await kernel.start(on_started=_mark_started)
    assert started is True
    await kernel.shutdown()


async def test_kernel_run_loop_commands_events_and_venue_switch(
    tmp_ctx: Context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    gateways: list[FakeGateway] = []

    def _build_fake_gateway(venue: Venue, sink: object) -> FakeGateway:
        gw = FakeGateway(venue=venue)
        gw.balances = [Money(Amount(1234.0), Currency.USDT)]
        gateways.append(gw)
        return gw

    monkeypatch.setattr(tmp_ctx.svc.gateway, "gateway", _build_fake_gateway)

    acc = make_account("Main")
    kernel = Kernel(tmp_ctx, venue=Venue.BYBIT, account=acc)

    flushes = 0
    venue_events: list[VenueChanged] = []
    bal_events: list[BalancesSynced] = []

    kernel.bus.subscribe(VenueChanged, venue_events.append)
    kernel.bus.subscribe(BalancesSynced, bal_events.append)

    await kernel.start()
    assert len(gateways) == 1
    assert gateways[0].connected is True

    def _inc_flush() -> None:
        nonlocal flushes
        flushes += 1

    loop_task = asyncio.create_task(kernel.run_loop(on_flush=_inc_flush))

    # Даём отработать стартовому sync() аккаунта
    await asyncio.sleep(0.02)
    assert acc.balance(Currency.USDT) == Money(Amount(1234.0), Currency.USDT)

    # Отправляем команду и внешнее событие от шлюза из другого потока
    kernel.send_command(SyncBalances())
    await asyncio.to_thread(
        kernel.send_event,
        PositionClosed(make_iid("BYBIT.PERPETUAL.SOLUSDT")),
    )
    await asyncio.sleep(0.02)
    assert len(bal_events) == 1

    # Вытеснение актива вызывает callback в DataEngine
    kernel._on_asset_evict(
        make_iid("BYBIT.PERPETUAL.BTCUSDT"),
        Perpetual(make_perp_info("BTCUSDT")),
    )

    # Повторный выбор текущей биржи — no-op
    kernel.send_command(SelectVenue(Venue.BYBIT))
    await asyncio.sleep(0.01)
    assert venue_events == []

    # Переключение на другую биржу (TBANK) перезапускает шлюз и чистит state
    kernel.send_command(SelectVenue(Venue.TBANK))
    await asyncio.sleep(0.02)
    assert kernel.venue is Venue.TBANK
    assert len(venue_events) == 1
    assert gateways[0].disconnected is True
    assert gateways[1].connected is True
    assert kernel.state.account.current is None

    # Ошибка в фоновой задаче перехватывается _run_safe и не роняет цикл
    async def _boom() -> None:
        raise ValueError("Background failure")

    kernel.spawn(_boom())
    await asyncio.sleep(0.01)

    kernel.stop()
    # Будим loop_task отправкой валидного события после stop()
    kernel.send_event(PositionClosed(make_iid("BYBIT.PERPETUAL.SOLUSDT")))
    await asyncio.wait_for(loop_task, timeout=1.0)
    await kernel.shutdown()
    assert flushes >= 1
