# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from collections.abc import Sequence

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QTabWidget, QWidget

from avin.app.ui_context import UiContext
from avin.app.widget.account.balance_tree import BalanceTree
from avin.app.widget.account.order_tree import OrderTree
from avin.app.widget.account.position_tree import PositionTree
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.event.account import (
    AccountChanged,
    AccountSynced,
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
        self.set_balances(tuple(account.balances.values()))
        self.set_positions(tuple(account.positions.values()))
        self.set_orders(tuple(account.orders.values()))

    def set_balances(self, balances: Sequence[Money]) -> None:
        self._balance_tree.set(balances)
        self._balance_label.set_text(_format_corner_balance(balances))

    def set_positions(self, positions: Sequence[Position]) -> None:
        self._position_tree.set(positions)
        count = len(positions)
        title = f"Position ({count})" if count > 0 else "Position"
        self.set_tab_text(_POS_TAB, title)

    def set_orders(self, orders: Sequence[AnyOrder]) -> None:
        self._order_tree.set(orders)
        count = len(orders)
        title = f"Order ({count})" if count > 0 else "Order"
        self.set_tab_text(_ORD_TAB, title)

    def _setup_ui(self) -> None:
        self._position_tree = PositionTree(self._ui, parent=self)
        self._order_tree = OrderTree(self._ui, parent=self)
        self._balance_tree = BalanceTree(parent=self)

        self.add_tab(self._position_tree, "Position")
        self.add_tab(self._order_tree, "Order")
        self.add_tab(self._balance_tree, "Balance")

        self._balance_label = QLabel("", parent=self)
        self._balance_label.set_object_name("AccountCornerBalance")
        self.set_corner_widget(
            self._balance_label,
            Qt.Corner.TopRightCorner,
        )

    def _subscribe(self) -> None:
        self._ui.bus.subscribe(AccountChanged, self._on_account_changed)
        self._ui.bus.subscribe(AccountSynced, self._on_account_synced)
        self._ui.bus.subscribe(BalancesSynced, self._on_balances_synced)
        self._ui.bus.subscribe(OrdersSynced, self._on_orders_synced)
        self._ui.bus.subscribe(PositionsSynced, self._on_positions_synced)

    def _on_account_changed(self, event: AccountChanged) -> None:
        self.set_account(event.account)

    def _on_account_synced(self, event: AccountSynced) -> None:
        self.set_account(event.account)

    def _on_balances_synced(self, event: BalancesSynced) -> None:
        self.set_balances(event.balances)

    def _on_orders_synced(self, event: OrdersSynced) -> None:
        self.set_orders(event.orders)

    def _on_positions_synced(self, event: PositionsSynced) -> None:
        self.set_positions(event.positions)


def _format_corner_balance(balances: Sequence[Money]) -> str:
    if not balances:
        return ""

    for money in balances:
        if money.currency is Currency.USDT:
            return str(money)

    return str(balances[0])
