"""The icon next to the clock that keeps quick copy available."""
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QMenu, QSystemTrayIcon

from . import theme
from .hotkey import NAME as HOTKEY


def app_icon() -> QIcon:
    return QIcon(str(theme.ASSETS / "icon.ico"))


class Tray(QSystemTrayIcon):
    def __init__(self, window):
        super().__init__(app_icon(), window)
        self.window_ = window
        self.setToolTip("PROMPT DB")
        self.menu = QMenu()
        self.menu.aboutToShow.connect(self.fill)  # filled each time, so the language is current
        self.fill()
        self.setContextMenu(self.menu)
        self.activated.connect(self.on_click)

    def fill(self):
        t = self.window_.settings.t
        self.menu.clear()
        self.menu.addAction(t("tray_open"), self.window_.reveal)
        self.menu.addAction(t("quick", shortcut=HOTKEY), self.window_.open_quick)
        self.menu.addSeparator()
        self.menu.addAction(t("quit"), self.window_.quit)

    def on_click(self, reason):
        if reason in (self.ActivationReason.Trigger, self.ActivationReason.DoubleClick):
            self.window_.reveal()
