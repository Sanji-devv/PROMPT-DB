"""Palette, typography and Qt stylesheet.

A tinted desk with one white sheet on it. Whatever is chosen turns into the same
white paper. Plum marks what you can press; the yellow of the logo is kept for
{{blanks}}, so the part of a prompt that still needs you is what stands out.
"""
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

ASSETS = Path(__file__).resolve().parent / "assets"

LIGHT = dict(
    ground="#ECE9EF",      # the desk: window background
    surface="#FFFFFF",     # the sheet, inputs, chosen rows
    raised="#F5F2F7",      # fill area, code, chips
    ink="#231A29",         # primary text
    ink_soft="#4B3F52",    # secondary text
    muted="#6A5F71",       # metadata, captions
    line="#DDD7E2",        # hairlines
    line_strong="#C4BBCB", # input borders
    accent="#6A2458",      # primary button, focus, checked
    accent_hover="#873472",
    on_accent="#FFFFFF",
    selected="#E3DBE8",
    hover="#E2DCE7",
    slot="#FFE04A",        # a blank that is still open
    slot_ink="#2A2500",
    filled="#FFF4B8",      # a blank that has a value
    filled_ink="#2A2500",
    match="#E3C8EC",       # search words found in a text
    danger="#B3261E",
    danger_soft="#FBECEA",
    added="#1D6B43",       # text added since an old version
    added_soft="#E0F1E7",
)

DARK = dict(
    ground="#17121A",
    surface="#231D27",
    raised="#2D2632",
    ink="#F1ECF4",
    ink_soft="#CFC6D5",
    muted="#A498AC",
    line="#382F3E",
    line_strong="#524759",
    accent="#E3A6D3",
    accent_hover="#F0BEE2",
    on_accent="#2A0F23",
    selected="#40364A",
    hover="#2A232F",
    slot="#F5D63C",
    slot_ink="#211D00",
    filled="#51460F",
    filled_ink="#FBEDA3",
    match="#654A74",
    danger="#F0918A",
    danger_soft="#3A2321",
    added="#8BD3AB",
    added_soft="#1F3529",
)

# The first family exists on Windows 11 only.
BODY = ["Segoe UI Variable Text", "Segoe UI"]
DISPLAY = ["Segoe UI Variable Display", "Segoe UI"]
MONO = ["Cascadia Mono", "Consolas"]


def font(size, weight=QFont.Weight.Normal) -> QFont:
    """The interface font, for text that is painted by hand."""
    result = QFont(BODY)
    result.setPointSizeF(size)
    result.setWeight(weight)
    return result


def family(names) -> str:
    return ", ".join(f'"{name}"' for name in names)


def colors(dark: bool) -> dict:
    return DARK if dark else LIGHT


def apply(app, dark: bool):
    # Also gives the window's own title bar the theme of the app.
    app.styleHints().setColorScheme(Qt.ColorScheme.Dark if dark else Qt.ColorScheme.Light)
    app.setStyleSheet(stylesheet(dark))


def stylesheet(dark: bool) -> str:
    c = colors(dark)
    chevron = (ASSETS / f"chevron-{'dark' if dark else 'light'}.svg").as_posix()
    check = (ASSETS / f"check{'-dark' if dark else ''}.svg").as_posix()
    # Text sizes: 8.5 caption, 9.5 interface, 11 reading, 22 title. Weights: 400 and 600.
    return f"""
    * {{
        font-family: {family(BODY)};
        font-size: 9.5pt;
        color: {c['ink']};
    }}
    QMainWindow, QDialog, QMessageBox {{ background: {c['surface']}; }}
    #desk {{ background: {c['ground']}; }}
    #sheet {{
        background: {c['surface']};
        border: 1px solid {c['line']};
        border-radius: 14px;
    }}
    #detailBody {{ background: {c['surface']}; }}
    #dock {{
        background: {c['raised']};
        border-top: 1px solid {c['line']};
        border-bottom-left-radius: 13px;
        border-bottom-right-radius: 13px;
    }}
    #dockFields {{ background: {c['raised']}; }}
    #sidePanel {{ background: {c['raised']}; border-left: 1px solid {c['line']}; }}
    #popup {{ background: {c['surface']}; border: 1px solid {c['line_strong']}; }}
    QLabel, QCheckBox {{ background: transparent; }}
    QScrollArea {{ border: none; background: transparent; }}
    QSplitter::handle {{ background: transparent; }}

    #wordmark {{ font-family: {family(DISPLAY)}; font-size: 13pt; font-weight: 600; }}
    #title {{ font-family: {family(DISPLAY)}; font-size: 22pt; font-weight: 600; }}
    #subtitle {{ font-size: 11pt; font-weight: 600; }}
    #heading {{ font-size: 9.5pt; font-weight: 600; color: {c['ink_soft']}; }}
    #caption {{ font-size: 8.5pt; color: {c['muted']}; }}
    #muted {{ color: {c['muted']}; }}
    #description {{ color: {c['ink_soft']}; font-size: 11pt; }}
    #problem {{ color: {c['danger']}; }}
    #empty {{ color: {c['muted']}; }}
    #keycap {{
        background: {c['raised']};
        border: 1px solid {c['line']};
        border-radius: 4px;
        padding: 0px 4px;
        font-size: 8.5pt;
        color: {c['muted']};
    }}
    #slotPill {{
        color: {c['muted']};
        font-size: 8.5pt;
        padding: 2px 8px;
        border-radius: 9px;
    }}
    #slotPill[open="true"] {{
        background: {c['slot']};
        color: {c['slot_ink']};
        font-weight: 600;
    }}
    #chipText {{
        color: {c['muted']};
        font-size: 8.5pt;
        padding: 4px 4px;
    }}
    #quick {{
        background: {c['ground']};
        border: 1px solid {c['line_strong']};
    }}
    #quickForm {{ background: {c['ground']}; }}
    #divider {{
        background: {c['line']};
        min-height: 1px;
        max-height: 1px;
    }}

    QPushButton {{
        background: {c['surface']};
        border: 1px solid {c['line_strong']};
        border-radius: 10px;
        padding: 7px 14px;
        min-height: 20px;
    }}
    QPushButton:hover {{ background: {c['hover']}; }}
    QPushButton:pressed {{ background: {c['selected']}; }}
    QPushButton:focus, QMessageBox QPushButton:default {{ border-color: {c['accent']}; }}
    QPushButton:disabled {{ color: {c['muted']}; border-color: {c['line']}; }}
    QPushButton#primary {{
        background: {c['accent']};
        color: {c['on_accent']};
        border-color: {c['accent']};
        font-weight: 600;
    }}
    QPushButton#primary:hover {{
        background: {c['accent_hover']};
        border-color: {c['accent_hover']};
    }}
    QPushButton#primary:focus {{ border: 2px solid {c['muted']}; }}
    QPushButton#primary:focus {{ padding: 6px 13px; }}
    QPushButton#primary:disabled {{
        background: {c['raised']};
        color: {c['muted']};
        border-color: {c['line']};
    }}
    QPushButton#ghost, QPushButton#iconBtn, QPushButton#filter, QPushButton#danger {{
        background: transparent;
        border-color: transparent;
    }}
    QPushButton#ghost {{ color: {c['ink_soft']}; padding: 7px 12px; }}
    QPushButton#iconBtn {{ padding: 0px; }}
    QPushButton#filter {{
        color: {c['ink_soft']};
        border-radius: 15px;
        min-height: 18px;
        padding: 5px 12px;
    }}
    QPushButton#filter:checked {{
        background: {c['surface']};
        border-color: {c['line_strong']};
        color: {c['accent']};
        font-weight: 600;
    }}
    QPushButton#chip {{
        background: {c['raised']};
        border-color: transparent;
        border-radius: 12px;
        color: {c['ink_soft']};
        font-size: 8.5pt;
        min-height: 16px;
        padding: 3px 10px;
    }}
    QPushButton#chip:hover {{ background: {c['selected']}; color: {c['ink']}; }}
    QPushButton#chip:focus {{ border-color: {c['accent']}; }}
    QPushButton#chip:disabled {{ color: {c['muted']}; }}
    QPushButton#danger {{ color: {c['danger']}; }}
    QPushButton#ghost:hover, QPushButton#iconBtn:hover, QPushButton#filter:hover:!checked {{
        background: {c['hover']};
    }}
    QPushButton#danger:hover {{ background: {c['danger_soft']}; }}
    QPushButton#ghost:focus, QPushButton#iconBtn:focus, QPushButton#filter:focus {{
        border-color: {c['accent']};
    }}
    QPushButton#danger:focus {{ border-color: {c['danger']}; }}
    QPushButton::menu-indicator {{
        image: url("{chevron}");
        width: 12px;
        height: 12px;
        subcontrol-origin: padding;
        subcontrol-position: center right;
        right: 10px;
    }}
    QPushButton#iconBtn::menu-indicator {{ image: none; width: 0px; }}
    QPushButton[menu="true"] {{ padding-right: 28px; }}
    QCheckBox {{ spacing: 8px; }}
    QCheckBox::indicator {{
        width: 14px;
        height: 14px;
        border: 1px solid {c['line_strong']};
        border-radius: 4px;
        background: {c['surface']};
    }}
    QCheckBox::indicator:hover, QCheckBox::indicator:focus {{ border-color: {c['accent']}; }}
    QCheckBox::indicator:checked {{
        background: {c['accent']};
        border-color: {c['accent']};
        image: url("{check}");
    }}

    QLineEdit, QTextEdit, QPlainTextEdit, QComboBox {{
        background: {c['surface']};
        border: 1px solid {c['line_strong']};
        border-radius: 10px;
        padding: 7px 10px;
        selection-background-color: {c['accent']};
        selection-color: {c['on_accent']};
    }}
    QLineEdit, QComboBox {{ min-height: 20px; }}
    QLineEdit:hover, QTextEdit:hover, QPlainTextEdit:hover, QComboBox:hover {{
        border-color: {c['muted']};
    }}
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus {{
        border-color: {c['accent']};
    }}
    QLineEdit#titleField {{ font-size: 14pt; font-weight: 600; }}
    QLineEdit#search {{
        border-color: {c['line']};
        border-radius: 12px;
        padding: 8px 12px;
        font-size: 11pt;
    }}
    QLineEdit#search:hover {{ border-color: {c['line_strong']}; }}
    QLineEdit#search:focus {{ border-color: {c['accent']}; }}
    QComboBox QLineEdit, QComboBox QLineEdit:hover, QComboBox QLineEdit:focus {{
        border: none;
        padding: 0px;
        min-height: 0px;
        background: transparent;
    }}
    QComboBox::drop-down {{
        border: none;
        width: 24px;
    }}
    QComboBox::down-arrow {{
        image: url("{chevron}");
        width: 12px;
        height: 12px;
    }}
    QComboBox#flat {{
        background: transparent;
        border-color: transparent;
        color: {c['ink_soft']};
        padding: 3px 8px;
    }}
    QComboBox#flat:hover {{ background: {c['hover']}; }}
    QComboBox#flat:focus {{ border-color: {c['accent']}; }}
    QComboBox QAbstractItemView {{
        background: {c['surface']};
        border: 1px solid {c['line_strong']};
        padding: 4px;
        selection-background-color: {c['selected']};
        selection-color: {c['ink']};
    }}

    #promptText {{
        background: transparent;
        border: 1px solid transparent;
        border-radius: 0px;
        padding: 8px 0px;
        font-size: 11pt;
    }}
    #promptText:focus {{ border-bottom-color: {c['line_strong']}; }}
    #promptText[sheet="true"] {{
        background: {c['ground']};
        border: 1px solid {c['line']};
        border-radius: 10px;
        padding: 16px 20px;
    }}
    #promptText[sheet="true"]:focus {{ border-color: {c['muted']}; }}
    #promptText[mono="true"] {{
        background: {c['raised']};
        font-family: {family(MONO)};
        font-size: 9.5pt;
    }}

    QListWidget, QListView {{
        background: transparent;
        border: none;
        outline: none;
    }}
    #versions::item {{
        padding: 8px 10px;
        border-radius: 8px;
    }}
    #versions::item:hover {{ background: {c['hover']}; }}
    #versions::item:selected {{
        background: {c['selected']};
        color: {c['ink']};
    }}

    QMenu {{
        background: {c['surface']};
        border: 1px solid {c['line_strong']};
        padding: 4px;
    }}
    QMenu::item {{
        padding: 8px 24px 8px 12px;
        border-radius: 4px;
    }}
    QMenu::item:selected {{ background: {c['selected']}; }}
    QMenu::separator {{
        height: 1px;
        background: {c['line']};
        margin: 4px 8px;
    }}

    QTabWidget::pane {{
        border: none;
        border-top: 1px solid {c['line']};
        margin-top: -1px;
    }}
    QTabBar::tab {{
        background: transparent;
        padding: 8px 16px;
        color: {c['muted']};
        border-bottom: 2px solid transparent;
    }}
    QTabBar::tab:hover {{ color: {c['ink']}; }}
    QTabBar::tab:selected {{
        color: {c['ink']};
        border-bottom-color: {c['accent']};
    }}

    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 4px 2px 4px 0px;
    }}
    QScrollBar:horizontal {{
        background: transparent;
        height: 8px;
        margin: 0px 4px 2px 4px;
    }}
    QScrollBar::handle {{
        background: {c['line_strong']};
        border-radius: 3px;
        min-height: 28px;
        min-width: 28px;
    }}
    QScrollBar::handle:hover {{ background: {c['muted']}; }}
    QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{
        background: none;
        border: none;
        width: 0;
        height: 0;
    }}

    #toast {{
        background: {c['ink']};
        color: {c['surface']};
        border-radius: 10px;
        padding: 10px 16px;
    }}
    QToolTip {{
        background: {c['ink']};
        color: {c['surface']};
        border: none;
        padding: 4px 8px;
        font-size: 8.5pt;
    }}
    """
