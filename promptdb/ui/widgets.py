"""Small building blocks shared by the windows."""
from datetime import datetime

from PyQt6.QtCore import QDateTime, QLocale, QRect, QRectF, QSize, Qt
from PyQt6.QtGui import (QColor, QFont, QFontMetrics, QIcon, QImageReader, QPainter, QPainterPath,
                         QPen, QPixmap, QSyntaxHighlighter, QTextCharFormat)
from PyQt6.QtWidgets import QFrame, QLabel, QMessageBox, QPlainTextEdit, QPushButton, QStyle, QStyledItemDelegate

from ..templating import PATTERN
from . import theme

PROMPT_ROLE = Qt.ItemDataRole.UserRole


def label(text="", name="", wrap=False, selectable=False):
    """User text goes through here, so it is never interpreted as HTML."""
    widget = QLabel()
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setText(text)
    widget.setObjectName(name)
    widget.setWordWrap(wrap)
    if selectable:
        widget.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return widget


def button(text, action, name=""):
    widget = QPushButton(text)
    widget.setObjectName(name)
    widget.setAutoDefault(False)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.clicked.connect(lambda: action())
    return widget


def menu_button(text, menu, name=""):
    widget = QPushButton(text)
    widget.setObjectName(name)
    widget.setProperty("menu", "true")
    widget.setAutoDefault(False)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    menu.setParent(widget, menu.windowFlags())
    widget.setMenu(menu)
    return widget


def divider():
    line = QFrame()
    line.setObjectName("divider")
    line.setFixedHeight(1)
    return line


def local_date(iso, language):
    try:
        moment = datetime.fromisoformat(iso).astimezone()
    except ValueError:
        return iso
    return QLocale(language).toString(
        QDateTime(moment.year, moment.month, moment.day, moment.hour, moment.minute, moment.second),
        "d MMMM yyyy HH:mm",
    )


def load_image(path, box: QSize):
    """The image scaled down to fit the box, or None if it is missing or unreadable."""
    if not path:
        return None
    reader = QImageReader(path)
    reader.setAutoTransform(True)
    size = reader.size()
    if size.isValid() and (size.width() > box.width() or size.height() > box.height()):
        reader.setScaledSize(size.scaled(box, Qt.AspectRatioMode.KeepAspectRatio))
    image = reader.read()
    return None if image.isNull() else QPixmap.fromImage(image)


def swatch(color: str) -> QIcon:
    pixmap = QPixmap(14, 14)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    painter.drawEllipse(QRectF(3, 3, 8, 8))
    painter.end()
    return QIcon(pixmap)


def dropped_file(event, types):
    """Path of a dragged local file of one of these types, or None."""
    for url in event.mimeData().urls():
        if url.isLocalFile() and url.toLocalFile().lower().endswith(types):
            return url.toLocalFile()
    return None


def ask(parent, text, yes, no, default=False) -> bool:
    """A yes/no question. Enter means no unless default is True."""
    box = QMessageBox(parent)
    box.setWindowTitle("PROMPT DB")
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setText(text)
    accept = box.addButton(yes, QMessageBox.ButtonRole.AcceptRole if default else QMessageBox.ButtonRole.DestructiveRole)
    refuse = box.addButton(no, QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(accept if default else refuse)
    box.setEscapeButton(refuse)
    box.exec()
    return box.clickedButton() is accept


def tell(parent, text):
    box = QMessageBox(parent)
    box.setWindowTitle("PROMPT DB")
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setText(text)
    box.exec()


class SlotHighlighter(QSyntaxHighlighter):
    """Marks the {{blanks}} that are still open."""

    def __init__(self, document, colors):
        super().__init__(document)
        self.set_colors(colors)

    def set_colors(self, colors):
        self.format = QTextCharFormat()
        self.format.setBackground(QColor(colors["slot"]))
        self.format.setForeground(QColor(colors["slot_ink"]))
        self.format.setFontWeight(QFont.Weight.DemiBold)
        self.rehighlight()

    def highlightBlock(self, text):
        # Qt counts UTF-16 units; Python counts characters (an emoji is one vs. two).
        def units(s):
            return len(s.encode("utf-16-le", "surrogatepass")) // 2
        for match in PATTERN.finditer(text):
            self.setFormat(units(text[:match.start()]), units(match.group()), self.format)


class PromptText(QPlainTextEdit):
    """Read-only text that grows with its content; the page scrolls, not the box."""

    def __init__(self, colors):
        super().__init__()
        self.setObjectName("promptText")
        self.setReadOnly(True)
        self.setTabChangesFocus(True)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.highlighter = SlotHighlighter(self.document(), colors)
        self.document().documentLayout().documentSizeChanged.connect(lambda _: self.fit())

    def set_mono(self, mono):
        self.setProperty("mono", "true" if mono else "false")
        self.style().unpolish(self)
        self.style().polish(self)
        self.fit()

    def fit(self):
        lines = max(1, int(self.document().size().height()))
        height = lines * self.fontMetrics().lineSpacing() + 2 * int(self.document().documentMargin()) + 34
        if self.height() != height:
            self.setFixedHeight(height)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit()

    def wheelEvent(self, event):
        event.ignore()  # let the page scroll


class NavDelegate(QStyledItemDelegate):
    """Sidebar row with left dot/icon, label, and right-aligned pill count."""

    COUNT_ROLE = Qt.ItemDataRole.UserRole + 1
    DOT_ROLE = Qt.ItemDataRole.UserRole + 2
    HEIGHT = 29

    def __init__(self, parent, settings):
        super().__init__(parent)
        self.settings = settings

    def sizeHint(self, option, index):
        return QSize(180, self.HEIGHT)

    def paint(self, painter, option, index):
        c = theme.colors(self.settings.dark)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        rect = option.rect.adjusted(2, 1, -2, -1)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if selected:
            painter.setBrush(QColor(c["accent_soft"]))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(QRectF(rect), 8, 8)
        elif hovered:
            painter.setBrush(QColor(c["hover"]))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(QRectF(rect), 8, 8)

        dot_color = index.data(self.DOT_ROLE)
        left = rect.left() + 10
        if dot_color:
            painter.setBrush(QColor(dot_color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QRectF(left, rect.center().y() - 3.5, 7, 7))
            left += 15

        count = index.data(self.COUNT_ROLE)
        right = rect.right() - 8
        if count:
            count_font = QFont(theme.BODY)
            count_font.setPointSizeF(8)
            count_font.setWeight(QFont.Weight.DemiBold)
            painter.setFont(count_font)
            text = str(count)
            fm = QFontMetrics(count_font)
            pill_w = max(20, fm.horizontalAdvance(text) + 10)
            pill_h = 18
            pill_rect = QRectF(right - pill_w, rect.center().y() - pill_h / 2, pill_w, pill_h)
            painter.setBrush(QColor(c["surface"] if selected else c["raised"]))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(pill_rect, 6, 6)
            painter.setPen(QColor(c["accent_text"] if selected else c["muted"]))
            painter.drawText(pill_rect.toRect(), Qt.AlignmentFlag.AlignCenter, text)
            right -= pill_w + 6

        font = QFont(theme.BODY)
        font.setPointSizeF(9.5)
        font.setWeight(QFont.Weight.DemiBold if selected else QFont.Weight.Medium)
        painter.setFont(font)
        painter.setPen(QColor(c["accent_text"] if selected else c["ink_soft"]))
        label_text = index.data(Qt.ItemDataRole.DisplayRole) or ""
        fitted = QFontMetrics(font).elidedText(label_text, Qt.TextElideMode.ElideRight, right - left)
        painter.drawText(QRect(left, rect.top(), right - left, rect.height()),
                         Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextSingleLine, fitted)
        painter.restore()


class PromptDelegate(QStyledItemDelegate):
    """Floating rounded card row with accent dot/bar, title, preview, model & tags."""

    HEIGHT = 96

    def __init__(self, parent, settings):
        super().__init__(parent)
        self.settings = settings
        self.thumbnails = {}

    def sizeHint(self, option, index):
        return QSize(240, self.HEIGHT)

    def thumbnail(self, path):
        if path not in self.thumbnails:
            self.thumbnails[path] = load_image(path, QSize(56, 56))
        return self.thumbnails[path]

    def paint(self, painter, option, index):
        prompt = index.data(PROMPT_ROLE)
        c = theme.colors(self.settings.dark)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        card = option.rect.adjusted(10, 4, -10, -4)
        kind_color = QColor(theme.KIND_COLORS[prompt.kind])

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Card surface + crisp border
        fill = c["selected"] if selected else c["surface"]
        border = c["accent"] if selected else (c["line_strong"] if hovered else c["line"])
        painter.setBrush(QColor(fill))
        painter.setPen(QPen(QColor(border), 1.5 if selected else 1.0))
        painter.drawRoundedRect(QRectF(card), 10, 10)

        # Subtle rounded vertical kind indicator inside selected/all cards
        bar_h = card.height() - 24
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(kind_color)
        painter.drawRoundedRect(QRectF(card.left() + 8, card.top() + 12, 3.5, bar_h), 1.75, 1.75)

        left = card.left() + 20
        right = card.right() - 14
        picture = self.thumbnail(prompt.image_path) if prompt.image_path else None
        if picture:
            thumb_rect = QRectF(right - 52, card.center().y() - 26, 52, 52)
            path = QPainterPath()
            path.addRoundedRect(thumb_rect, 7, 7)
            painter.save()
            painter.setClipPath(path)
            painter.drawPixmap(thumb_rect.toRect(), picture)
            painter.restore()
            right -= 62

        # Favorite star (warm gold)
        title_right = right
        if prompt.favorite:
            star_font = QFont(theme.BODY)
            star_font.setPointSizeF(11)
            painter.setFont(star_font)
            painter.setPen(QColor(c["star"]))
            painter.drawText(QRect(right - 18, card.top() + 11, 18, 22), Qt.AlignmentFlag.AlignCenter, "★")
            title_right = right - 22

        # Title
        title_font = QFont(theme.DISPLAY)
        title_font.setPointSizeF(10.5)
        title_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(title_font)
        painter.setPen(QColor(c["ink"]))
        title_text = QFontMetrics(title_font).elidedText(
            prompt.title, Qt.TextElideMode.ElideRight, max(20, title_right - left)
        )
        painter.drawText(QRect(left, card.top() + 11, title_right - left, 22),
                         Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextSingleLine, title_text)

        # Preview line
        preview_font = QFont(theme.BODY)
        preview_font.setPointSizeF(8.75)
        painter.setFont(preview_font)
        painter.setPen(QColor(c["muted"]))
        preview = " ".join((prompt.description or prompt.body or prompt.negative)[:240].split())
        preview_text = QFontMetrics(preview_font).elidedText(
            preview, Qt.TextElideMode.ElideRight, max(20, right - left)
        )
        painter.drawText(QRect(left, card.top() + 34, right - left, 19),
                         Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextSingleLine, preview_text)

        # Bottom metadata row: tags/kind pill + optional model
        meta_font = QFont(theme.BODY)
        meta_font.setPointSizeF(8)
        meta_font.setWeight(QFont.Weight.Medium)
        painter.setFont(meta_font)
        fm = QFontMetrics(meta_font)
        x = left
        y = card.top() + 58
        pill_h = 20

        kind_label = self.settings.t("kind_" + prompt.kind)
        chips = [(kind_label, c["raised"], c["ink_soft"])]
        if prompt.model:
            chips.append((prompt.model, c["hover"], c["muted"]))
        for tag in prompt.tags[:2]:
            chips.append((f"#{tag}", c["accent_soft"], c["accent_text"]))

        for text, bg, fg in chips:
            elided = fm.elidedText(text, Qt.TextElideMode.ElideRight, 110)
            w = fm.horizontalAdvance(elided) + 14
            if x + w > right:
                break
            pill_rect = QRectF(x, y, w, pill_h)
            painter.setBrush(QColor(bg))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(pill_rect, 6, 6)
            painter.setPen(QColor(fg))
            painter.drawText(pill_rect.toRect(), Qt.AlignmentFlag.AlignCenter, elided)
            x += w + 6

        if prompt.use_count:
            used_text = f"{prompt.use_count}×"
            uw = fm.horizontalAdvance(used_text)
            if x + uw < right:
                painter.setPen(QColor(c["muted"]))
                painter.drawText(QRect(right - uw, y, uw, pill_h),
                                 Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, used_text)

        painter.restore()
