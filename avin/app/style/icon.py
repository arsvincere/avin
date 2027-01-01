# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from avin.app.style.theme import KANAGAWA


class _LazyIcon:
    def __init__(self, rel_path: str) -> None:
        self._rel_path = rel_path
        self._icon: QIcon | None = None

    def __get__(self, obj: object, owner: type | None = None) -> QIcon:
        if self._icon is None:
            self._icon = _load_icon(self._rel_path)
        return self._icon


class _FileIcons:
    DIR = _LazyIcon("file/dir.svg")
    FILE = _LazyIcon("file/file.svg")


class _ToolIcons:
    ACCOUNT = _LazyIcon("tool/account.svg")
    ANALYTIC = _LazyIcon("tool/analytic.svg")
    DOM = _LazyIcon("tool/dom.svg")
    CHART = _LazyIcon("tool/chart.svg")
    CONFIG = _LazyIcon("tool/config.svg")
    DATA = _LazyIcon("tool/data.svg")
    FILTER = _LazyIcon("tool/filter.svg")
    INFORMER = _LazyIcon("tool/informer.svg")
    LOG = _LazyIcon("tool/log.svg")
    NOTE = _LazyIcon("tool/note.svg")
    ORDER = _LazyIcon("tool/order.svg")
    REPORT = _LazyIcon("tool/report.svg")
    SCANNER = _LazyIcon("tool/scanner.svg")
    SHUTDOWN = _LazyIcon("tool/shutdown.svg")
    SIMULATOR = _LazyIcon("tool/simulator.svg")
    STRATEGY = _LazyIcon("tool/strategy.svg")
    SUMMARY = _LazyIcon("tool/summary.svg")
    TESTER = _LazyIcon("tool/tester.svg")
    TAPE = _LazyIcon("tool/tape.svg")
    TRADE = _LazyIcon("tool/trade.svg")
    TRADER = _LazyIcon("tool/trader.svg")
    VENUE = _LazyIcon("tool/venue.svg")
    WATCHLIST = _LazyIcon("tool/watchlist.svg")


class _BtnIcons:
    ADD = _LazyIcon("btn/add.svg")
    BAR = _LazyIcon("btn/bar.svg")
    CANCEL = _LazyIcon("btn/cancel.svg")
    CLOSE = _LazyIcon("btn/close.svg")
    CONVERT = _LazyIcon("btn/convert.svg")
    CUNDLE = _LazyIcon("btn/cundle.svg")
    DELETE = _LazyIcon("btn/delete.svg")
    DOWN = _LazyIcon("btn/down.svg")
    DOWNLOAD = _LazyIcon("btn/download.svg")
    EDIT = _LazyIcon("btn/edit.svg")
    EXTRACT = _LazyIcon("btn/extract.svg")
    HIDE = _LazyIcon("btn/hide.svg")
    LEFT = _LazyIcon("btn/left.svg")
    LIST = _LazyIcon("btn/list.svg")
    NO = _LazyIcon("btn/no.svg")
    OK = _LazyIcon("btn/ok.svg")
    MORE = _LazyIcon("btn/more.svg")
    PAUSE = _LazyIcon("btn/pause.svg")
    REFRESH = _LazyIcon("btn/refresh.svg")
    REMOVE = _LazyIcon("btn/remove.svg")
    RENAME = _LazyIcon("btn/rename.svg")
    RIGHT = _LazyIcon("btn/right.svg")
    RUN = _LazyIcon("btn/run.svg")
    SAVE = _LazyIcon("btn/save.svg")
    SEARCH = _LazyIcon("btn/search.svg")
    STOP = _LazyIcon("btn/stop.svg")
    UP = _LazyIcon("btn/up.svg")
    UPDATE = _LazyIcon("btn/update.svg")
    UPLOAD = _LazyIcon("btn/upload.svg")
    YES = _LazyIcon("btn/yes.svg")


class _LogoIcons:
    BYBIT = _LazyIcon("logo/bybit_light.svg")
    TBANK = _LazyIcon("logo/tbank_light.svg")


class Icon:
    btn = _BtnIcons()
    file = _FileIcons()
    tool = _ToolIcons()
    logo = _LogoIcons()


_ICON_DIR = Path(__file__).resolve().parent / "icon"
_SOURCE_COLOR = "#cccccc"


def _load_icon(
    rel_path: str,
    color: str = KANAGAWA.fg_secondary,
    active_color: str = KANAGAWA.accent,
    size: int = 24,
) -> QIcon:
    path = _ICON_DIR / rel_path
    if not path.is_file():
        raise FileNotFoundError(f"Icon not found: {path}")

    svg_text = path.read_text(encoding="utf-8")

    icon = QIcon()
    icon.addPixmap(
        _render_svg(svg_text, color, size),
        QIcon.Mode.Normal,
        QIcon.State.Off,
    )
    icon.addPixmap(
        _render_svg(svg_text, KANAGAWA.fg_primary, size),
        QIcon.Mode.Active,
        QIcon.State.Off,
    )
    icon.addPixmap(
        _render_svg(svg_text, active_color, size),
        QIcon.Mode.Normal,
        QIcon.State.On,
    )
    icon.addPixmap(
        _render_svg(svg_text, active_color, size),
        QIcon.Mode.Active,
        QIcon.State.On,
    )
    return icon


def _render_svg(svg_text: str, color: str, size: int) -> QPixmap:
    colored = svg_text.replace(_SOURCE_COLOR, color)
    data = QByteArray(colored.encode("utf-8"))
    renderer = QSvgRenderer(data)
    if not renderer.isValid():
        raise ValueError("Invalid SVG icon data")

    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return pixmap
