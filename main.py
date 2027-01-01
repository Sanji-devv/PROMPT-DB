"""PROMPT DB desktop app. Run: python main.py"""
import sys

if __name__ == "__main__" and "--mcp" in sys.argv[1:]:
    # The built .exe is also the server for AI tools; that needs no window.
    from promptdb.mcp_server import main as serve
    serve()
    sys.exit()

import ctypes
import sqlite3
import traceback

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from promptdb import covers, paths, portability
from promptdb.settings import Settings
from promptdb.store import Store
from promptdb.ui.hotkey import NAME, Hotkey
from promptdb.ui.instance import listen, show_running
from promptdb.ui.main_window import MainWindow
from promptdb.ui.widgets import tell


def main():
    if sys.platform == "win32" and not getattr(sys, "frozen", False):
        # Otherwise the taskbar shows the icon of python.exe.
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PromptDB")
    app = QApplication(sys.argv)
    app.setApplicationName("PROMPT DB")
    app.setStyle("Fusion")
    if show_running():
        return 0
    settings = Settings()

    def on_error(kind, error, trace):
        traceback.print_exception(kind, error, trace)
        parent = QApplication.activeWindow()
        tell(parent, f"{settings.t('error')}\n\n{error}")
    sys.excepthook = on_error

    with Store(paths.database_path()) as store:
        # Backups are best-effort: a full disk or locked backup folder should
        # not prevent the user from opening the archive and fixing the issue.
        def backup_daily():
            try:
                store.backup_daily(paths.backup_dir())
            except (OSError, sqlite3.Error):
                traceback.print_exc()
        backup_daily()
        migrated = True
        try:
            portability.migrate_legacy(store, paths.LEGACY_DATA)
        except (OSError, ValueError, sqlite3.Error):
            traceback.print_exc()
            migrated = False
        try:
            covers.adopt(store, paths.image_dir())
        except sqlite3.Error:
            traceback.print_exc()
        window = MainWindow(store, settings)
        if settings.get("window_maximized", False):
            window.showMaximized()
        else:
            window.show()
        if not migrated:
            tell(window, settings.t("migrate_failed"))
        server = listen(window.reveal)
        # The app can stay open for days next to the clock.
        timer = QTimer(interval=60 * 60 * 1000)
        timer.timeout.connect(backup_daily)
        timer.start()
        hotkey = Hotkey(window.open_quick)
        if not hotkey.active:
            window.say(settings.t("hotkey_taken", shortcut=NAME))
        try:
            return app.exec()
        finally:
            hotkey.release()
            server.close()


if __name__ == "__main__":
    sys.exit(main())
