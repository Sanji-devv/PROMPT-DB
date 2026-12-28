"""PROMPT DB desktop app. Run: python main.py"""
import sys
import sqlite3
import traceback

from PyQt6.QtWidgets import QApplication

from promptdb import paths, portability
from promptdb.settings import Settings
from promptdb.store import Store
from promptdb.ui.main_window import MainWindow
from promptdb.ui.widgets import tell


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("PROMPT DB")
    app.setStyle("Fusion")
    settings = Settings()

    def on_error(kind, error, trace):
        traceback.print_exception(kind, error, trace)
        parent = QApplication.activeWindow()
        tell(parent, f"{settings.t('error')}\n\n{error}")
    sys.excepthook = on_error

    with Store(paths.database_path()) as store:
        # Backups are best-effort: a full disk or locked backup folder should
        # not prevent the user from opening the archive and fixing the issue.
        try:
            store.backup_daily(paths.backup_dir())
        except OSError:
            traceback.print_exc()
        migrated = True
        try:
            portability.migrate_legacy(store, paths.LEGACY_DATA)
        except (OSError, ValueError, sqlite3.Error):
            traceback.print_exc()
            migrated = False
        window = MainWindow(store, settings)
        if settings.get("window_maximized", False):
            window.showMaximized()
        else:
            window.show()
        if not migrated:
            tell(window, settings.t("migrate_failed"))
        return app.exec()


if __name__ == "__main__":
    sys.exit(main())
