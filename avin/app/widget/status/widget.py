# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from PySide6.QtCore import Qt, QTimer, Slot
from PySide6.QtWidgets import QLabel, QStatusBar, QWidget

from avin.app.style.manager import ThemeManager
from avin.app.ui_context import UiContext
from avin.core.msg import AvinCritical, AvinError, AvinInfo, AvinWarning


class StatusBar(QStatusBar):
    def __init__(self, parent: QWidget, ui: UiContext) -> None:
        super().__init__(parent)
        self._ui = ui
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)

        self._setup_ui()
        self._subscribe_bus()
        self._connect_signals()

    # ── Setup ───────────────────────────────────────────────────────────────

    def _setup_ui(self) -> None:
        self._message = QLabel(self)
        self._message.setTextFormat(Qt.TextFormat.RichText)
        self.addWidget(self._message, stretch=1)

        self._status = QLabel(self)
        self._status.setText(
            "CPU: 22%  |  "
            "RAM: 1.5 gb  |  "
            "Kernel: 9999 msg/sec  |  "
            "Cache: 1501 asset  |  "
            "Ping: 1 ms"
        )
        self.addPermanentWidget(self._status)

    def _subscribe_bus(self) -> None:
        self._ui.bus.subscribe(AvinInfo, self._on_info)
        self._ui.bus.subscribe(AvinWarning, self._on_warning)
        self._ui.bus.subscribe(AvinError, self._on_error)
        self._ui.bus.subscribe(AvinCritical, self._on_critical)

    def _connect_signals(self) -> None:
        self._timer.timeout.connect(self._on_timeout)

    # ── Handler ─────────────────────────────────────────────────────────────

    def _on_info(self, msg: AvinInfo) -> None:
        color = ThemeManager.current().theme.info
        text = f'<span style="color: {color}; white-space: pre;">   </span>'
        self._set_text(text, msg.message, msg.detail, _INFO_TIMEOUT_MS)

    def _on_warning(self, msg: AvinWarning) -> None:
        color = ThemeManager.current().theme.warning
        text = f'<span style="color: {color}; white-space: pre;">   </span>'
        self._set_text(text, msg.message, msg.detail, _WARN_TIMEOUT_MS)

    def _on_error(self, msg: AvinError) -> None:
        color = ThemeManager.current().theme.error
        text = f'<span style="color: {color};"><b> ERR </b></span>'
        self._set_text(text, msg.message, msg.detail, _ERR_TIMEOUT_MS)

    def _on_critical(self, msg: AvinCritical) -> None:
        color = ThemeManager.current().theme.error  # TODO: critical in theme
        text = f'<span style="color: {color};"><b> BUG </b></span>'
        self._set_text(text, msg.message, msg.detail, timeout_ms=None)

    # ── Slot ────────────────────────────────────────────────────────────────

    @Slot()
    def _on_timeout(self) -> None:
        self._message.clear()

    # ── Internal ────────────────────────────────────────────────────────────

    def _set_text(
        self,
        text: str,
        message: str,
        detail: str | None,
        timeout_ms: int | None,
    ) -> None:
        if detail is not None:
            text += f"<b>{message}:</b> {detail}"
        else:
            text += f"<b>{message}</b>"

        self._message.setText(text)
        if timeout_ms is not None:
            self._timer.start(timeout_ms)
        else:
            self._timer.stop()


_INFO_TIMEOUT_MS = 5_000
_WARN_TIMEOUT_MS = 10_000
_ERR_TIMEOUT_MS = 15_000
