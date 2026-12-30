"""The icon next to the clock that keeps quick copy available."""
from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import QMenu, QSystemTrayIcon

from . import theme
from .hotkey import NAME as HOTKEY


def app_icon() -> QIcon:
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(theme.LIGHT["ink"]))
    painter.drawRoundedRect(QRectF(2, 2, 60, 60), 14, 14)
    # Lines of a prompt, with one blank to fill in.
    for color, x, y, width in (("#FFFFFF", 14, 15, 36), (theme.LIGHT["slot"], 14, 28, 22),
                               ("#FFFFFF", 40, 28, 10), ("#FFFFFF", 14, 41, 26)):
        painter.setBrush(QColor(color))
        painter.drawRoundedRect(QRectF(x, y, width, 8), 2, 2)
    painter.end()
    return QIcon(pixmap)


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
