"""Palette, typography and Qt stylesheet.

Everything is a neutral grey. The only bright colour is the highlighter yellow
of a {{blank}}, so the part of a prompt that still needs you is what stands out.
"""
from pathlib import Path

from PyQt6.QtCore import Qt

ASSETS = Path(__file__).resolve().parent / "assets"

LIGHT = dict(
    ground="#F3F3F1",      # sidebar
    list_bg="#FAFAF9",     # list pane
    surface="#FFFFFF",     # reading pane, inputs
    raised="#F3F3F1",      # code blocks, keycaps
    ink="#1B1C1A",         # primary text
    ink_soft="#434541",    # secondary text
    muted="#686A66",       # metadata, captions
    line="#E6E6E3",        # hairlines
    line_strong="#D2D3CF", # input borders
    accent="#1B1C1A",      # primary button, focus, checked
    accent_hover="#3A3C38",
    on_accent="#FFFFFF",
    selected="#E7E7E4",
    hover="#EEEEEB",
    slot="#FFE54A",        # a blank that is still open
    slot_ink="#2A2500",
    filled="#FFF6BF",      # a blank that has a value
    filled_ink="#2A2500",
    match="#D5D7D2",       # search words found in a text
    danger="#B3261E",
    danger_soft="#FBECEA",
    added="#1D6B43",       # text added since an old version
    added_soft="#E0F1E7",
)

DARK = dict(
    ground="#151615",
    list_bg="#1A1B1A",
    surface="#1F201F",
    raised="#282928",
    ink="#EDEEEB",
    ink_soft="#C6C8C3",
    muted="#9C9E99",
    line="#2D2F2D",
    line_strong="#414340",
    accent="#EDEEEB",
    accent_hover="#FFFFFF",
    on_accent="#1B1C1A",
    selected="#313331",
    hover="#262826",
    slot="#F2D93B",
    slot_ink="#211D00",
    filled="#4B4417",
    filled_ink="#F7EDA6",
    match="#50534F",
    danger="#F0918A",
    danger_soft="#3A2321",
    added="#8BD3AB",
    added_soft="#1F3529",
)

BODY = "Segoe UI"
DISPLAY = '"Segoe UI Variable Display", "Segoe UI"'  # large text; Windows 10 has only the second
MONO = "Cascadia Mono, Consolas"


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
    # Text sizes: 8.5 caption, 9.5 interface, 11 reading, 20 title. Weights: 400 and 600.
    return f"""
    * {{
        font-family: "{BODY}";
        font-size: 9.5pt;
        color: {c['ink']};
    }}
    QMainWindow, QDialog, QMessageBox {{ background: {c['surface']}; }}
    #sidebar {{ background: {c['ground']}; border-right: 1px solid {c['line']}; }}
    #listPane {{ background: {c['list_bg']}; border-right: 1px solid {c['line']}; }}
    #detailPane, #detailBody {{ background: {c['surface']}; }}
    #actionBar {{ background: {c['surface']}; border-top: 1px solid {c['line']}; }}
    QLabel, QCheckBox {{ background: transparent; }}
    QScrollArea {{ border: none; background: transparent; }}
    QSplitter::handle {{ background: transparent; width: 1px; }}

    #wordmark {{ font-family: {DISPLAY}; font-size: 12pt; font-weight: 600; }}
    #title {{ font-family: {DISPLAY}; font-size: 20pt; font-weight: 600; }}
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
        background: {c['list_bg']};
        border: 1px solid {c['line_strong']};
    }}
    #quickForm {{ background: {c['list_bg']}; }}
    #divider {{
        background: {c['line']};
        min-height: 1px;
        max-height: 1px;
    }}

    QPushButton {{
        background: {c['surface']};
        border: 1px solid {c['line_strong']};
        border-radius: 8px;
        padding: 7px 14px;
        min-height: 20px;
    }}
    QPushButton:hover {{ background: {c['hover']}; }}
    QPushButton:pressed {{ background: {c['selected']}; }}
    QPushButton:focus, QMessageBox QPushButton:default {{ border-color: {c['accent']}; }}
    QPushButton:disabled {{ color: {c['muted']}; border-color: {c['line']}; }}
    QPushButton#primary, QPushButton#primaryIcon {{
        background: {c['accent']};
        color: {c['on_accent']};
        border-color: {c['accent']};
        font-weight: 600;
    }}
    QPushButton#primary:hover, QPushButton#primaryIcon:hover {{
        background: {c['accent_hover']};
        border-color: {c['accent_hover']};
    }}
    QPushButton#primary:focus, QPushButton#primaryIcon:focus {{ border: 2px solid {c['muted']}; }}
    QPushButton#primary:focus {{ padding: 6px 13px; }}
    QPushButton#primary:disabled {{
        background: {c['raised']};
        color: {c['muted']};
        border-color: {c['line']};
    }}
    QPushButton#ghost, QPushButton#iconBtn, QPushButton#sidebarBtn, QPushButton#danger {{
        background: transparent;
        border-color: transparent;
    }}
    QPushButton#ghost {{ color: {c['ink_soft']}; padding: 7px 12px; }}
    QPushButton#primaryIcon, QPushButton#iconBtn {{ padding: 0px; }}
    QPushButton#sidebarBtn {{
        color: {c['ink_soft']};
        padding: 5px 8px;
        text-align: left;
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
    QPushButton#ghost:hover, QPushButton#iconBtn:hover, QPushButton#sidebarBtn:hover {{
        background: {c['hover']};
    }}
    QPushButton#danger:hover {{ background: {c['danger_soft']}; }}
    QPushButton#ghost:focus, QPushButton#iconBtn:focus, QPushButton#sidebarBtn:focus {{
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
        border-radius: 8px;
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
    QLineEdit#titleField {{ font-size: 11pt; font-weight: 600; }}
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
        background: {c['list_bg']};
        border: 1px solid {c['line']};
        border-radius: 10px;
        padding: 16px 20px;
    }}
    #promptText[sheet="true"]:focus {{ border-color: {c['muted']}; }}
    #promptText[mono="true"] {{
        background: {c['raised']};
        font-family: {MONO};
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

    #noticeBar {{
        background: {c['accent']};
        color: {c['on_accent']};
    }}
    QToolTip {{
        background: {c['ink']};
        color: {c['surface']};
        border: none;
        padding: 4px 8px;
        font-size: 8.5pt;
    }}
    """
