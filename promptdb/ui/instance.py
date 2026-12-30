"""Keeps one copy of the app per archive: a second start shows the first window."""
import ctypes
import hashlib
import sys

from PyQt6.QtNetwork import QLocalServer, QLocalSocket

from .. import paths


def _name():
    return "PromptDB-" + hashlib.sha256(str(paths.data_dir()).lower().encode()).hexdigest()[:16]


def show_running() -> bool:
    """Ask a copy that is already running to show itself. False if there is none."""
    socket = QLocalSocket()
    socket.connectToServer(_name())
    if not socket.waitForConnected(500):
        return False
    if sys.platform == "win32":
        # Windows lets only the program just started hand over the foreground.
        ctypes.windll.user32.AllowSetForegroundWindow(-1)
    socket.write(b"show")
    socket.waitForBytesWritten(500)
    socket.disconnectFromServer()
    return True


def listen(show) -> QLocalServer:
    """Call show() whenever another copy is started. Keep the returned server."""
    server = QLocalServer()

    def answer():
        connection = server.nextPendingConnection()
        if connection:
            connection.disconnected.connect(connection.deleteLater)
            show()
    server.newConnection.connect(answer)
    QLocalServer.removeServer(_name())  # left behind after a crash on Linux and macOS
    server.listen(_name())
    return server
