# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘


import PySide6QtAds as QtAds
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
)


class DockManager(QtAds.CDockManager):
    def __init__(self, parent: QMainWindow) -> None:
        # Включает живую перерисовку виджетов прямо во время перетаскивания
        # сплиттера между панелями
        QtAds.CDockManager.setConfigFlag(  # type: ignore
            QtAds.CDockManager.eConfigFlag.OpaqueSplitterResize, True
        )
        # Отслеживает, в какой именно док-панели сейчас находится фокус ввода
        # QApplication.focusWidget(), и помечает её активной
        QtAds.CDockManager.setConfigFlag(  # type: ignore
            QtAds.CDockManager.eConfigFlag.FocusHighlighting, True
        )
        # Убирает кнопку закрытия [X] с активной вкладки
        # (закрытие остаётся доступным через контекстное меню вкладки)
        QtAds.CDockManager.setConfigFlag(  # type: ignore
            QtAds.CDockManager.eConfigFlag.ActiveTabHasCloseButton, False
        )
        # Убирает кнопку закрытия области [X] из заголовка дока
        # (закрытие остаётся доступным через контекстное меню вкладки)
        QtAds.CDockManager.setConfigFlag(  # type: ignore
            QtAds.CDockManager.eConfigFlag.DockAreaHasCloseButton, False
        )
        # Убирает кнопку открепления (undock) из заголовка дока
        # (открепить панель можно перетаскиванием или через контекстное меню)
        QtAds.CDockManager.setConfigFlag(  # type: ignore
            QtAds.CDockManager.eConfigFlag.DockAreaHasUndockButton, False
        )
        # Убирает выпадающую стрелку списка вкладок (▼) из заголовка дока
        QtAds.CDockManager.setConfigFlag(  # type: ignore
            QtAds.CDockManager.eConfigFlag.DockAreaHasTabsMenuButton, False
        )
        # Включает механизм автоскрытия панелей (pin/unpin к краям окна,
        # как в IDE/VS Code), но без добавления кнопки-булавки в заголовок
        QtAds.CDockManager.setAutoHideConfigFlags(  # type: ignore
            QtAds.CDockManager.eAutoHideFlag.AutoHideFeatureEnabled
        )

        super().__init__(parent)
        self.setStyleSheet("")  # type: ignore


class Dock(QtAds.CDockWidget):
    def __init__(
        self,
        parent: QMainWindow,
        title: str,
        widget: QWidget,
        closable: bool = False,
    ) -> None:
        super().__init__(title, parent=parent)  # type: ignore

        self.setObjectName(f"{title}Dock")
        self.setWidget(widget)  # type: ignore
        self.setFeature(_DELETE_ON_CLOSE, closable)  # type: ignore


_DELETE_ON_CLOSE = QtAds.CDockWidget.DockWidgetFeature.DockWidgetDeleteOnClose
