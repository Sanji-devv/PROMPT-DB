"""Modern palette, typography and Qt stylesheet (Linear/Raycast-inspired)."""
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"

LIGHT = dict(
    ground="#F3F4F6",      # sidebar
    list_bg="#F8F9FB",     # list pane
    surface="#FFFFFF",     # detail pane & inputs
    raised="#F3F4F6",      # prompt blocks / subtle cards
    card="#F9FAFB",        # grouped sections
    ink="#111827",         # primary text
    ink_soft="#374151",    # secondary body text
    muted="#6B7280",       # metadata / captions
    line="#E5E7EB",        # crisp hairlines
    line_strong="#D1D5DB", # input borders
    accent="#4F46E5",      # modern indigo
    accent_text="#4F46E5", # indigo for text
    accent_hover="#4338CA",
    accent_soft="#EEF2FF", # soft selection tint
    on_accent="#FFFFFF",
    selected="#EEF2FF",
    hover="#F3F4F6",
    slot="#FEF3C7",        # warm amber variable highlight
    slot_ink="#92400E",
    star="#F59E0B",        # warm gold favorite star
    danger="#DC2626",
    danger_soft="#FEF2F2",
    danger_border="#FECACA",
    added="#047857",       # text added since an old version
    added_soft="#D1FAE5",
)

DARK = dict(
    ground="#0D1017",      # sidebar (deep obsidian)
    list_bg="#121620",     # list pane
    surface="#161B27",     # detail pane
    raised="#1D2333",      # prompt blocks / subtle cards
    card="#1B2130",        # grouped sections
    ink="#F3F4F6",         # primary text
    ink_soft="#D1D5DB",    # secondary body text
    muted="#8B95A7",       # metadata / captions
    line="#252C3D",        # crisp hairlines
    line_strong="#31394F", # input borders
    accent="#6366F1",      # luminous indigo
    accent_text="#A5B4FC", # lighter indigo, readable as text
    accent_hover="#818CF8",
    accent_soft="#232846", # soft selection tint
    on_accent="#FFFFFF",
    selected="#1F2640",
    hover="#1C2232",
    slot="#4A3611",        # warm amber variable highlight
    slot_ink="#FDE68A",
    star="#FBBF24",        # warm gold favorite star
    danger="#F87171",
    danger_soft="#2E1A1F",
    danger_border="#5C2B33",
    added="#6EE7B7",       # text added since an old version
    added_soft="#12352B",
)

# Balanced, modern dot/spine colour per prompt kind (legible in both themes).
KIND_COLORS = dict(
    image="#EC4899",   # pink
    video="#F97316",   # orange
    audio="#8B5CF6",   # violet
    chat="#14B8A6",    # teal
    system="#3B82F6",  # blue
    code="#10B981",    # emerald
    writing="#EAB308", # amber
    other="#64748B",   # slate
)

DISPLAY = "Segoe UI"
BODY = "Segoe UI"
MONO = "Cascadia Mono, Consolas"


def colors(dark: bool) -> dict:
    return DARK if dark else LIGHT


def stylesheet(dark: bool) -> str:
    c = colors(dark)
    chevron = (ASSETS / f"chevron-{'dark' if dark else 'light'}.svg").as_posix()
    check = (ASSETS / "check.svg").as_posix()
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
    QLabel, QCheckBox {{ background: transparent; }}
    QScrollArea {{ border: none; background: transparent; }}
    QSplitter::handle {{ background: transparent; width: 1px; }}

    #wordmark {{
        font-family: "{DISPLAY}";
        font-size: 13.5pt;
        font-weight: 700;
        color: {c['ink']};
        letter-spacing: 0.4px;
    }}
    #wordmarkSub {{
        font-size: 8pt;
        color: {c['muted']};
    }}
    #title {{
        font-family: "{DISPLAY}";
        font-size: 20pt;
        font-weight: 700;
        color: {c['ink']};
    }}
    #heading {{
        font-family: "{DISPLAY}";
        font-size: 8.5pt;
        font-weight: 700;
        color: {c['muted']};
        letter-spacing: 0.6px;
    }}
    #muted {{ color: {c['muted']}; font-size: 9pt; }}
    #description {{ color: {c['ink_soft']}; font-size: 10pt; }}
    #problem {{ color: {c['danger']}; font-size: 9pt; font-weight: 600; }}
    #empty {{ color: {c['muted']}; font-size: 10pt; }}

    #card {{
        background: {c['card']};
        border: 1px solid {c['line']};
        border-radius: 12px;
    }}
    #divider {{
        background: {c['line']};
        min-height: 1px;
        max-height: 1px;
    }}
    #pill {{
        background: {c['raised']};
        border: 1px solid {c['line']};
        border-radius: 6px;
        padding: 2px 9px;
        font-size: 8.5pt;
        font-weight: 600;
        color: {c['ink_soft']};
    }}
    #tagPill {{
        background: {c['accent_soft']};
        border-radius: 6px;
        padding: 2px 8px;
        font-size: 8.5pt;
        font-weight: 500;
        color: {c['accent_text']};
    }}
    #navCount {{
        color: {c['muted']};
        font-size: 8.5pt;
        font-weight: 600;
        padding: 1px 6px;
        border-radius: 6px;
        background: {c['hover']};
    }}

    QPushButton, QToolButton {{
        background: {c['surface']};
        border: 1px solid {c['line_strong']};
        border-radius: 8px;
        padding: 6px 14px;
        font-weight: 500;
        color: {c['ink']};
    }}
    QPushButton:hover, QToolButton:hover {{
        background: {c['hover']};
        border-color: {c['muted']};
    }}
    QPushButton:pressed, QToolButton:pressed {{
        background: {c['selected']};
    }}
    QPushButton:focus, QToolButton:focus {{
        border-color: {c['accent']};
    }}
    QPushButton#primary {{
        background: {c['accent']};
        color: {c['on_accent']};
        border: 1px solid {c['accent']};
        font-weight: 600;
    }}
    QPushButton#primary:hover {{
        background: {c['accent_hover']};
        border-color: {c['accent_hover']};
    }}
    QPushButton#ghost {{
        background: transparent;
        border: 1px solid transparent;
        color: {c['ink_soft']};
        padding: 6px 10px;
    }}
    QPushButton#ghost:hover {{
        background: {c['hover']};
        border-color: {c['line']};
        color: {c['ink']};
    }}
    QPushButton#danger {{
        background: {c['danger_soft']};
        border: 1px solid {c['danger_border']};
        color: {c['danger']};
        font-weight: 600;
    }}
    QPushButton#danger:hover {{
        background: {c['danger']};
        border-color: {c['danger']};
        color: #FFFFFF;
    }}
    QPushButton#star {{
        font-size: 16pt;
        padding: 2px 8px;
        background: transparent;
        border: 1px solid transparent;
        border-radius: 8px;
        color: {c['star']};
    }}
    QPushButton#star:hover {{
        background: {c['hover']};
        border-color: {c['line']};
    }}
    QPushButton#sidebarBtn {{
        background: {c['surface']};
        border: 1px solid {c['line']};
        border-radius: 8px;
        padding: 7px 12px;
        font-weight: 500;
    }}
    QPushButton#sidebarBtn:hover {{
        background: {c['accent_soft']};
        border-color: {c['accent']};
        color: {c['accent_text']};
    }}
    QPushButton::menu-indicator {{
        image: url("{chevron}");
        width: 12px;
        height: 12px;
        subcontrol-origin: padding;
        subcontrol-position: center right;
        right: 10px;
    }}
    QPushButton[menu="true"] {{ padding-right: 28px; }}
    QCheckBox::indicator {{
        width: 15px;
        height: 15px;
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
    QLineEdit:hover, QTextEdit:hover, QPlainTextEdit:hover, QComboBox:hover {{
        border-color: {c['muted']};
    }}
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus {{
        border: 1.5px solid {c['accent']};
    }}
    QLineEdit#searchBox {{
        background: {c['surface']};
        border: 1px solid {c['line']};
        border-radius: 9px;
        padding: 7px 12px;
    }}
    QLineEdit#searchBox:focus {{
        border: 1.5px solid {c['accent']};
    }}
    QComboBox {{
        padding: 5px 10px;
        font-size: 9pt;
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
    QComboBox QAbstractItemView {{
        background: {c['surface']};
        border: 1px solid {c['line_strong']};
        border-radius: 8px;
        padding: 4px;
        selection-background-color: {c['selected']};
        selection-color: {c['ink']};
    }}

    #promptText {{
        background: {c['raised']};
        border: 1px solid {c['line']};
        border-radius: 10px;
        padding: 14px 16px;
        font-size: 10.5pt;
        color: {c['ink']};
    }}
    #promptText[mono="true"] {{
        font-family: {MONO};
        font-size: 9.5pt;
    }}
    #promptText:focus {{
        border: 1.5px solid {c['accent']};
    }}

    QListWidget, QListView {{
        background: transparent;
        border: none;
        outline: none;
    }}
    #sections::item {{
        padding: 0px;
        margin: 1px 0px;
        border-radius: 8px;
        border: none;
    }}
    #sections::item:hover {{
        background: {c['hover']};
    }}
    #sections::item:selected {{
        background: {c['accent_soft']};
        color: {c['ink']};
    }}

    #versions::item {{
        padding: 7px 10px;
        border-radius: 8px;
    }}
    #versions::item:hover {{ background: {c['hover']}; }}
    #versions::item:selected {{
        background: {c['accent_soft']};
        color: {c['accent_text']};
    }}

    QMenu {{
        background: {c['surface']};
        border: 1px solid {c['line_strong']};
        border-radius: 10px;
        padding: 6px;
    }}
    QMenu::item {{
        padding: 7px 16px;
        border-radius: 6px;
    }}
    QMenu::item:selected {{
        background: {c['accent_soft']};
        color: {c['accent_text']};
    }}
    QMenu::separator {{
        height: 1px;
        background: {c['line']};
        margin: 5px 8px;
    }}

    QTabWidget::pane {{
        border: none;
        border-top: 1px solid {c['line']};
        margin-top: -1px;
    }}
    QTabBar::tab {{
        background: transparent;
        padding: 9px 16px;
        color: {c['muted']};
        font-weight: 500;
        border-bottom: 2px solid transparent;
    }}
    QTabBar::tab:hover {{
        color: {c['ink']};
    }}
    QTabBar::tab:selected {{
        color: {c['accent_text']};
        font-weight: 600;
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
    QScrollBar::handle:hover {{
        background: {c['muted']};
    }}
    QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{
        background: none;
        border: none;
        width: 0;
        height: 0;
    }}

    #noticeBar {{
        background: {c['accent_soft']};
        color: {c['accent_text']};
        border-top: 1px solid {c['line']};
        font-size: 9pt;
        font-weight: 600;
    }}
    QToolTip {{
        background: {c['ink']};
        color: {c['surface']};
        border: none;
        border-radius: 6px;
        padding: 5px 8px;
        font-size: 8.5pt;
    }}
    """
