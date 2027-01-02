"""One line-icon set for the whole app (24x24 grid, after Lucide, ISC licence)."""
from PyQt6.QtCore import QByteArray, QRectF, Qt
from PyQt6.QtGui import QIcon, QPainter, QPixmap
from PyQt6.QtSvg import QSvgRenderer

from . import theme

SHAPES = dict(
    all='<path d="m12 2 10 5-10 5L2 7Z"/><path d="m2 12 10 5 10-5"/><path d="m2 17 10 5 10-5"/>',
    favorite='<path d="m12 2 3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01Z"/>',
    trash='<path d="M3 6h18"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/>'
          '<path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
    # prompt kinds
    image='<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-4.5-4.5L6 21"/>',
    video='<rect x="2" y="6" width="14" height="12" rx="2"/><path d="m16 10 6-3v10l-6-3"/>',
    audio='<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
    chat='<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2Z"/>',
    system='<path d="M3 7h9"/><path d="M18 7h3"/><path d="M3 17h3"/><path d="M12 17h9"/>'
           '<circle cx="15" cy="7" r="3"/><circle cx="9" cy="17" r="3"/>',
    code='<path d="m16 18 6-6-6-6"/><path d="m8 6-6 6 6 6"/>',
    writing='<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
    other='<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v6h6"/>'
          '<path d="M8 13h8"/><path d="M8 17h5"/>',
    # actions
    search='<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    plus='<path d="M5 12h14"/><path d="M12 5v14"/>',
    close='<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    chevron='<path d="m6 9 6 6 6-6"/>',
    menu='<path d="M4 6h16"/><path d="M4 12h16"/><path d="M4 18h16"/>',
    check='<path d="M20 6 9 17l-5-5"/>',
    more='<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
    copy='<rect x="8" y="8" width="14" height="14" rx="2"/><path d="M4 16a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2"/>',
    archive='<rect x="2" y="3" width="20" height="5" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/>',
    connect='<path d="M12 22v-5"/><path d="M9 8V2"/><path d="M15 8V2"/><path d="M18 8v5a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V8Z"/>',
    sun='<circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="M2 12h2"/><path d="M20 12h2"/>'
        '<path d="m4.9 4.9 1.4 1.4"/><path d="m17.7 17.7 1.4 1.4"/><path d="m6.3 17.7-1.4 1.4"/><path d="m19.1 4.9-1.4 1.4"/>',
    moon='<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
)


def app_icon() -> QIcon:
    return QIcon(str(theme.ASSETS / "icon.ico"))


def paint_icon(painter, name, color, rect, filled=False):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="{color if filled else "none"}" '
           f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{SHAPES[name]}</svg>')
    QSvgRenderer(QByteArray(svg.encode())).render(painter, QRectF(rect))


def icon(name, color, filled=False) -> QIcon:
    result = QIcon()
    for size in (16, 20, 24, 32, 48):  # sharp at every display scale
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        paint_icon(painter, name, color, QRectF(0, 0, size, size), filled)
        painter.end()
        result.addPixmap(pixmap)
    return result
