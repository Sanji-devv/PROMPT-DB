"""A system-wide keyboard shortcut (Windows only; elsewhere it simply does not register)."""
import ctypes
import sys
from ctypes import wintypes

from PyQt6.QtCore import QAbstractNativeEventFilter, QTimer
from PyQt6.QtWidgets import QApplication

NAME = "Ctrl+Alt+P"
MODIFIERS = 0x0001 | 0x0002 | 0x4000  # Alt, Ctrl, no repeat while held down
KEY = ord("P")
WM_HOTKEY = 0x0312
HOTKEY_ID = 1


class Hotkey(QAbstractNativeEventFilter):
    def __init__(self, action):
        super().__init__()
        self.action, self.active = action, False
        if sys.platform == "win32":
            # Fails when another program already uses this shortcut.
            self.active = bool(ctypes.windll.user32.RegisterHotKey(None, HOTKEY_ID, MODIFIERS, KEY))
        if self.active:
            QApplication.instance().installNativeEventFilter(self)

    def nativeEventFilter(self, kind, message):
        # Only installed on Windows, where every message is a MSG.
        event = wintypes.MSG.from_address(int(message))
        if event.message == WM_HOTKEY and event.wParam == HOTKEY_ID:
            QTimer.singleShot(0, self.action)
            return True, 0
        return False, 0

    def release(self):
        if self.active:
            QApplication.instance().removeNativeEventFilter(self)
            ctypes.windll.user32.UnregisterHotKey(None, HOTKEY_ID)
            self.active = False
