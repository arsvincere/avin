# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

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
