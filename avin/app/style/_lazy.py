# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from avin.app.style.manager import ThemeManager


class LazyIcon:
    def __init__(self, rel_path: str, size: int = 32) -> None:
        self._rel_path: str = rel_path
        self._icon: QIcon | None = None
        self._size = size

    def __get__(self, obj: object, owner: type | None = None) -> QIcon:
        if self._icon is None:
            self._icon = _load_icon(self._rel_path, self._size)
        return self._icon


class LazyLogo:
    def __init__(self, rel_path: str, size: int = 500) -> None:
        self._rel_path: str = rel_path
        self._size: int = size
        self._icon: QIcon | None = None

    def __get__(self, obj: object, owner: type | None = None) -> QIcon:
        if self._icon is None:
            self._icon = _load_logo(self._rel_path, self._size)
        return self._icon


class FileIcons:
    DIR: LazyIcon = LazyIcon("file/dir.svg")
    FILE: LazyIcon = LazyIcon("file/file.svg")


class ToolIcons:
    ACCOUNT = LazyIcon("tool/account.svg")
    ANALYTIC = LazyIcon("tool/analytic.svg")
    CHART = LazyIcon("tool/chart.svg")
    CONFIG = LazyIcon("tool/config.svg")
    DATA = LazyIcon("tool/data.svg")
    DOM = LazyIcon("tool/dom.svg")
    FILTER = LazyIcon("tool/filter.svg")
    INFORMER = LazyIcon("tool/informer.svg")
    LOG = LazyIcon("tool/log.svg")
    NOTE = LazyIcon("tool/note.svg")
    ORDER = LazyIcon("tool/order.svg")
    PORT = LazyIcon("tool/port.svg")
    REPORT = LazyIcon("tool/report.svg")
    SCANNER = LazyIcon("tool/scanner.svg")
    SHUTDOWN = LazyIcon("tool/shutdown.svg")
    SIMULATOR = LazyIcon("tool/simulator.svg")
    STRATEGY = LazyIcon("tool/strategy.svg")
    SUMMARY = LazyIcon("tool/summary.svg")
    TAPE = LazyIcon("tool/tape.svg")
    TESTER = LazyIcon("tool/tester.svg")
    TRADE = LazyIcon("tool/trade.svg")
    TRADER = LazyIcon("tool/trader.svg")
    WATCHLIST = LazyIcon("tool/watchlist.svg")


class BtnIcons:
    ADD = LazyIcon("btn/add.svg")
    BAR = LazyIcon("btn/bar.svg")
    CANCEL = LazyIcon("btn/cancel.svg")
    CLOSE = LazyIcon("btn/close.svg")
    CONVERT = LazyIcon("btn/convert.svg")
    CUNDLE = LazyIcon("btn/cundle.svg")
    DELETE = LazyIcon("btn/delete.svg")
    DOWN = LazyIcon("btn/down.svg")
    DOWNLOAD = LazyIcon("btn/download.svg")
    EDIT = LazyIcon("btn/edit.svg")
    EXTRACT = LazyIcon("btn/extract.svg")
    HIDE = LazyIcon("btn/hide.svg")
    LEFT = LazyIcon("btn/left.svg")
    LIST = LazyIcon("btn/list.svg")
    NO = LazyIcon("btn/no.svg")
    OK = LazyIcon("btn/ok.svg")
    MORE = LazyIcon("btn/more.svg")
    PAUSE = LazyIcon("btn/pause.svg")
    REFRESH = LazyIcon("btn/refresh.svg")
    REMOVE = LazyIcon("btn/remove.svg")
    RENAME = LazyIcon("btn/rename.svg")
    RIGHT = LazyIcon("btn/right.svg")
    RUN = LazyIcon("btn/run.svg")
    SAVE = LazyIcon("btn/save.svg")
    SEARCH = LazyIcon("btn/search.svg")
    STOP = LazyIcon("btn/stop.svg")
    UP = LazyIcon("btn/up.svg")
    UPDATE = LazyIcon("btn/update.svg")
    UPLOAD = LazyIcon("btn/upload.svg")
    YES = LazyIcon("btn/yes.svg")


class LogoIcons:
    BYBIT = LazyLogo("bybit_light.svg")
    TBANK = LazyLogo("tbank_light.svg")


def _load_icon(rel_path: str, size: int) -> QIcon:
    path = _ICON_DIR / rel_path
    if not path.is_file():
        raise FileNotFoundError(f"Icon not found: {path}")

    t = ThemeManager.current().theme
    svg_text = path.read_text(encoding="utf-8")

    icon = QIcon()
    icon.addPixmap(
        _render_svg(svg_text, t.fg_secondary, size),
        QIcon.Mode.Normal,
        QIcon.State.Off,
    )
    icon.addPixmap(
        _render_svg(svg_text, t.fg_primary, size),
        QIcon.Mode.Active,
        QIcon.State.Off,
    )
    icon.addPixmap(
        _render_svg(svg_text, t.accent, size),
        QIcon.Mode.Normal,
        QIcon.State.On,
    )
    icon.addPixmap(
        _render_svg(svg_text, t.accent, size),
        QIcon.Mode.Active,
        QIcon.State.On,
    )
    return icon


def _load_logo(rel_path: str, size: int) -> QIcon:
    path = _LOGO_DIR / rel_path
    if not path.is_file():
        raise FileNotFoundError(f"Logo not found: {path}")

    svg_text = path.read_text(encoding="utf-8")
    icon = QIcon()
    icon.addPixmap(_render_raw_svg(svg_text, size))
    return icon


def _render_svg(svg_text: str, color: str, size: int) -> QPixmap:
    colored = svg_text.replace(_SOURCE_COLOR, color)
    return _render_raw_svg(colored, size)


def _render_raw_svg(svg_text: str, size: int) -> QPixmap:
    data = QByteArray(svg_text.encode("utf-8"))
    renderer = QSvgRenderer(data)
    if not renderer.isValid():
        raise ValueError("Invalid SVG icon data")

    renderer.setAspectRatioMode(Qt.AspectRatioMode.KeepAspectRatio)

    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    renderer.render(painter, QRectF(0.0, 0.0, float(size), float(size)))
    _ = painter.end()
    return pixmap


_RES_DIR = Path(__file__).resolve().parent.parent / "_res"
_LOGO_DIR = _RES_DIR / "logo"
_ICON_DIR = _RES_DIR / "icon"
_SOURCE_COLOR = "#cccccc"
