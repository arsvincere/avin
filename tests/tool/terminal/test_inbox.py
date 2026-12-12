# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio

import pytest
from avin.domain.command.account import (
    SyncAccount,
    SyncBalances,
    SyncOrders,
)
from avin.tool.terminal.inbox import TerminalInbox


async def test_terminal_inbox_before_start_and_basic_flow() -> None:
    inbox = TerminalInbox()
    assert inbox.is_closed is True
    assert inbox.is_empty is True
    assert list(inbox.drain_commands()) == []

    # До start() inbox закрыт -> send_command безопасный no-op
    inbox.send_command(SyncAccount())

    with pytest.raises(RuntimeError, match="TerminalInbox is not started"):
        await inbox.get()

    loop = asyncio.get_running_loop()
    inbox.start(loop)
    assert inbox.is_closed is False
    assert inbox.is_empty is True

    # Отправка из текущего и из фонового потоков
    c1 = SyncAccount()
    c2 = SyncBalances()
    c3 = SyncOrders()
    inbox.send_command(c1)
    await asyncio.to_thread(inbox.send_command, c2)
    await asyncio.sleep(0)
    inbox.send_command(c3)

    assert inbox.is_empty is False
    assert await inbox.get() == c1
    assert list(inbox.drain_commands()) == [c2, c3]
    assert inbox.is_empty is True

    # Проверка clear()
    inbox.send_command(c1)
    inbox.clear()
    assert inbox.is_empty is True

    # Проверка stop() и _Signal.STOP в get() и drain_commands()
    inbox.stop()
    assert inbox.is_closed is True
    assert await inbox.get() is None

    # Повторный stop() — no-op
    inbox.stop()

    # Проверка _Signal.STOP внутри drain_commands()
    inbox.start(loop)
    inbox.send_command(c1)
    inbox.stop()
    assert list(inbox.drain_commands()) == [c1]
