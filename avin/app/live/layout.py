# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

import msgspec
import PySide6QtAds as QtAds
from PySide6.QtCore import QByteArray
from PySide6.QtWidgets import QMainWindow


class WindowLayout(msgspec.Struct, frozen=True):
    geometry: bytes
    window_state: bytes
    dock_state: bytes

    @staticmethod
    def save(
        live_dir: Path,
        window: QMainWindow,
        dock_manager: QtAds.CDockManager,
    ) -> None:
        live_dir.mkdir(parents=True, exist_ok=True)
        layout = WindowLayout(
            geometry=bytes(window.saveGeometry().data()),
            window_state=bytes(window.saveState().data()),
            dock_state=bytes(dock_manager.saveState().data()),
        )
        path = live_dir / _LAYOUT_FILE
        path.write_bytes(msgspec.msgpack.encode(layout))

    @staticmethod
    def restore(
        live_dir: Path,
        window: QMainWindow,
        dock_manager: QtAds.CDockManager,
    ) -> bool:
        path = live_dir / _LAYOUT_FILE
        if not path.is_file():
            return False

        layout = msgspec.msgpack.decode(path.read_bytes(), type=WindowLayout)
        window.restoreGeometry(QByteArray(layout.geometry))
        window.restoreState(QByteArray(layout.window_state))
        dock_manager.restoreState(QByteArray(layout.dock_state))
        return True


_LAYOUT_FILE = "layout.bin"
