# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import numpy as np
from PySide6.QtWidgets import QWidget

from avin.app.ui_context import UiContext
from avin.app.widget.desk.toolbar.toolbar import DeskToolbar
from avin.app.widget.desk.view import DeskView
from avin.app.widget.kit import VBoxLayout
from avin.domain.event.asset import (
    AssetLoaded,
    ChartBackfilled,
    ChartLoaded,
    ChartNewBar,
    ChartUpdBar,
)


class DeskWidget(QWidget):
    def __init__(self, parent: QWidget, ui: UiContext) -> None:
        super().__init__(parent)
        self._ui = ui
        self._ = np.array([1, 2])

        self._setup_ui()
        self._subscribe_bus()
        self._connect_signals()

    def _setup_ui(self) -> None:
        self._toolbar = DeskToolbar(self, self._ui)
        self._view = DeskView(self)

        self._layout = VBoxLayout(self)
        self._layout.addWidget(self._toolbar)
        self._layout.addWidget(self._view)

    def _subscribe_bus(self) -> None:
        self._ui.bus.subscribe(AssetLoaded, self._on_asset_loaded)
        self._ui.bus.subscribe(ChartLoaded, self._on_chart_loaded)
        self._ui.bus.subscribe(ChartBackfilled, self._on_chart_backfilled)
        self._ui.bus.subscribe(ChartNewBar, self._on_chart_new_bar)
        self._ui.bus.subscribe(ChartUpdBar, self._on_chart_upd_bar)

    def _connect_signals(self) -> None: ...

    # ── Bus ─────────────────────────────────────────────────────────────────

    def _on_asset_loaded(self, event: AssetLoaded) -> None: ...
    def _on_chart_loaded(self, event: ChartLoaded) -> None: ...
    def _on_chart_backfilled(self, event: ChartBackfilled) -> None: ...
    def _on_chart_new_bar(self, event: ChartNewBar) -> None: ...
    def _on_chart_upd_bar(self, event: ChartUpdBar) -> None: ...
