# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtWidgets import (
    QTreeWidgetItem,
)

from avin.domain.instrument.instrument_id import InstrumentId


class WatchlistItem(QTreeWidgetItem):
    def __init__(self, iid: InstrumentId) -> None:
        super().__init__(
            [
                str(iid.ticker),
            ]
        )
        self._iid = iid

    @property
    def iid(self) -> InstrumentId:
        return self._iid
