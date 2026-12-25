# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtWidgets import (
    QTreeWidgetItem,
)

from avin.domain.instrument.symbol import Symbol


class WatchlistItem(QTreeWidgetItem):
    def __init__(self, iid: Symbol) -> None:
        super().__init__(
            [
                str(iid.ticker),
            ]
        )
        self._iid = iid

    @property
    def iid(self) -> Symbol:
        return self._iid
