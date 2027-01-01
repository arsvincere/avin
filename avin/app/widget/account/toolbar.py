# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

from PySide6.QtWidgets import QWidget

from avin.app.ui_context import UiContext
from avin.app.widget.kit import Menu, ToolBar, ToolButton
from avin.domain.account.account import Account
from avin.domain.market.currency import Currency
from avin.domain.market.money import Money


class AccountToolBar(ToolBar):
    def __init__(
        self,
        parent: QWidget,
        ui: UiContext,
        menu: Menu,
    ) -> None:
        super().__init__(parent)
        self._ui = ui

        self._setup_ui(menu)

    def set_current(self, account: Account | None) -> None:
        if account is None:
            self._current = None
            self.account_btn.setText("--")
            return

        self._current = account

        text = _format_balance(account.balances)
        self.account_btn.setText(f"{account.name} {text}")

        count = len(account.balances)
        text = f"Balance ({count})" if count > 0 else "Balance"
        self.balance.setText(text)

        count = len(account.positions)
        text = f"Position ({count})" if count > 0 else "Position"
        self.position.setText(text)

        count = len(account.orders)
        text = f"Order ({count})" if count > 0 else "Order"
        self.order.setText(text)

    def _setup_ui(self, menu: Menu) -> None:
        self.account_btn = ToolButton(
            self,
            text="--",
            popup=True,
            menu=menu,
        )
        self.balance = ToolButton(self, text="Balance")
        self.position = ToolButton(self, text="Position")
        self.order = ToolButton(self, text="Order")

        self.addWidget(self.account_btn)
        self.addWidget(self.balance)
        self.addWidget(self.position)
        self.addWidget(self.order)


def _format_balance(balances: Sequence[Money]) -> str:
    if not balances:
        return "Balance"

    for money in balances:
        if money.currency is Currency.USDT:
            return str(money)

    return str(balances[0])
