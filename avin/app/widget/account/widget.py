# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QTabWidget, QWidget

from avin.app.ui_context import UiContext
from avin.app.widget.account.balance_tree import BalanceTree
from avin.app.widget.account.order_tree import OrderTree
from avin.app.widget.account.position_tree import PositionTree
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.event.venue import (
    AccountsSynced,
    BalancesSynced,
    OrdersSynced,
    PositionsSynced,
)
from avin.domain.market.currency import Currency
from avin.domain.market.money import Money
from avin.domain.order.order import AnyOrder

_POS_TAB = 0
_ORD_TAB = 1
_BAL_TAB = 2


class AccountWidget(QTabWidget):
    def __init__(
        self,
        ui: UiContext,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self._ui = ui

        self._setup_ui()
        self._subscribe()

    def set_account(self, account: Account) -> None:
        self.set_balances(account.balances)
        self.set_positions(account.positions)
        self.set_orders(account.orders)

    def set_balances(self, balances: Sequence[Money]) -> None:
        self._balance_tree.set(balances)
        self._balance_label.setText(_format_corner_balance(balances))

    def set_positions(self, positions: Sequence[Position]) -> None:
        self._position_tree.set(positions)
        count = len(positions)
        title = f"Position ({count})" if count > 0 else "Position"
        self.setTabText(_POS_TAB, title)

    def set_orders(self, orders: Sequence[AnyOrder]) -> None:
        self._order_tree.set(orders)
        count = len(orders)
        title = f"Order ({count})" if count > 0 else "Order"
        self.setTabText(_ORD_TAB, title)

    def _setup_ui(self) -> None:
        self._position_tree = PositionTree(self._ui, parent=self)
        self._order_tree = OrderTree(self._ui, parent=self)
        self._balance_tree = BalanceTree(parent=self)

        self.addTab(self._position_tree, "Position")
        self.addTab(self._order_tree, "Order")
        self.addTab(self._balance_tree, "Balance")

        self._balance_label = QLabel("", parent=self)
        self._balance_label.setObjectName("AccountCornerBalance")
        self.setCornerWidget(
            self._balance_label,
            Qt.Corner.TopRightCorner,
        )

    def _subscribe(self) -> None:
        self._ui.bus.subscribe(AccountsSynced, self._on_accounts_synced)
        self._ui.bus.subscribe(BalancesSynced, self._on_balances_synced)
        self._ui.bus.subscribe(OrdersSynced, self._on_orders_synced)
        self._ui.bus.subscribe(PositionsSynced, self._on_positions_synced)

    def _on_accounts_synced(self, event: AccountsSynced) -> None:
        self.set_account(event.accounts[0])

    def _on_balances_synced(self, event: BalancesSynced) -> None:
        self.set_balances(event.account.balances)

    def _on_orders_synced(self, event: OrdersSynced) -> None:
        self.set_orders(event.account.orders)

    def _on_positions_synced(self, event: PositionsSynced) -> None:
        self.set_positions(event.account.positions)


def _format_corner_balance(balances: Sequence[Money]) -> str:
    if not balances:
        return ""

    for money in balances:
        if money.currency is Currency.USDT:
            return str(money)

    return str(balances[0])
