# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtWidgets import (
    QTreeWidgetItem,
)

from avin.domain.market.money import Money


class BalanceItem(QTreeWidgetItem):
    def __init__(self, money: Money) -> None:
        super().__init__(
            [
                str(money.currency),
                str(money.amount),
            ]
        )
        self._money = money

    @property
    def money(self) -> Money:
        return self._money
