# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtWidgets import QTreeWidgetItem

from avin.domain.account.position import Position


class PositionItem(QTreeWidgetItem):
    def __init__(self, position: Position) -> None:
        super().__init__(
            [
                str(position.symbol.ticker),
                str(position.dir),
                str(position.qty),
                str(position.avg_price),
                str(position.amount),
            ]
        )
        self._position = position

    @property
    def position(self) -> Position:
        return self._position
