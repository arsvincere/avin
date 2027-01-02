# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

from PySide6.QtCore import Slot
from PySide6.QtWidgets import QWidget

from avin.app.ui_context import UiContext
from avin.app.widget.account.balance_tree import BalanceTree
from avin.app.widget.account.order_tree import OrderTree
from avin.app.widget.account.position_tree import PositionTree
from avin.app.widget.account.toolbar import AccountToolBar
from avin.app.widget.kit import Action, Menu, VBoxLayout
from avin.domain.account.account import Account
from avin.domain.account.venue import Venue
from avin.domain.command.port import SyncAccounts
from avin.domain.event.port import (
    AccountsSynced,
    PortConnected,
    PortDisconnected,
)


class AccountWidget(QWidget):
    def __init__(
        self,
        parent: QWidget,
        ui: UiContext,
    ) -> None:
        super().__init__(parent)
        self._ui = ui
        self._current: Account | None = None

        self._setup_ui()
        self._subscribe_bus()
        self._connect_signals()

    def _setup_ui(self) -> None:
        self._menu = Menu(self)
        self._toolbar = AccountToolBar(self, self._ui, self._menu)
        self._balance_tree = BalanceTree(self)
        self._position_tree = PositionTree(self, self._ui)
        self._order_tree = OrderTree(self, self._ui)

        self._layout = VBoxLayout(self)
        self._layout.addWidget(self._toolbar)
        self._layout.addWidget(self._balance_tree)
        self._layout.addWidget(self._position_tree)
        self._layout.addWidget(self._order_tree)
        self._position_tree.hide()
        self._order_tree.hide()

    def _subscribe_bus(self) -> None:
        self._ui.bus.subscribe(AccountsSynced, self._on_accounts_synced)
        self._ui.bus.subscribe(PortConnected, self._on_port_connected)
        self._ui.bus.subscribe(PortDisconnected, self._on_port_disconnected)

    def _connect_signals(self) -> None:
        self._menu.triggered.connect(self._on_action_triggered)
        self._toolbar.balance.clicked.connect(self._on_balance_btn_clicked)
        self._toolbar.position.clicked.connect(self._on_position_btn_clicked)
        self._toolbar.order.clicked.connect(self._on_order_btn_clicked)

    # ── Bus ─────────────────────────────────────────────────────────────────

    def _on_accounts_synced(self, event: AccountsSynced) -> None:
        accounts = event.accounts
        self._set_accounts(accounts)

    def _on_port_connected(self, event: PortConnected) -> None:
        self._ui.sink.send_command(SyncAccounts(event.venue))

    def _on_port_disconnected(self, event: PortDisconnected) -> None:
        self._remove_accounts(event.venue)
        self._balance_tree.clear()
        self._position_tree.clear()
        self._order_tree.clear()

    # ── Slot ────────────────────────────────────────────────────────────────

    @Slot()
    def _on_action_triggered(self, action: Action) -> None:
        account: Account = action.data()
        self._set_account(account)

    @Slot()
    def _on_balance_btn_clicked(self) -> None:
        self._balance_tree.show()
        self._position_tree.hide()
        self._order_tree.hide()

    @Slot()
    def _on_position_btn_clicked(self) -> None:
        self._balance_tree.hide()
        self._position_tree.show()
        self._order_tree.hide()

    @Slot()
    def _on_order_btn_clicked(self) -> None:
        self._balance_tree.hide()
        self._position_tree.hide()
        self._order_tree.show()

    # ── Internal ────────────────────────────────────────────────────────────

    def _set_accounts(self, accounts: Sequence[Account]) -> None:
        self._menu.clear()

        for account in accounts:
            action = Action(parent=self._menu, text=account.name)
            action.setChecked(account == self._current)
            action.setData(account)
            self._menu.addAction(action)

        self._set_account(accounts[0])

    def _set_account(self, account: Account | None) -> None:
        if account is None:
            self._current = None
            self._toolbar.set_current(None)
            return

        self._toolbar.set_current(account)
        self._balance_tree.set(account.balances)
        self._position_tree.set(account.positions)
        self._order_tree.set(account.orders)

        for action in self._menu.actions():
            action.setChecked(action.text() == account.name)

    def _remove_accounts(self, venue: Venue) -> None:
        if self._current is not None and self._current.venue == venue:
            self._set_account(None)

        for action in tuple(self._menu.actions()):
            account: Account = action.data()
            if account.venue == venue:
                self._menu.removeAction(action)
