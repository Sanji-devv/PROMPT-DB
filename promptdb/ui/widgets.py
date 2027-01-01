"""Small building blocks shared by the windows."""
from datetime import datetime

from PyQt6.QtCore import QDateTime, QLocale, QPoint, QRect, QRectF, QSize, Qt
from PyQt6.QtGui import (QColor, QFont, QFontMetrics, QImageReader, QPainter, QPainterPath,
                         QPixmap, QSyntaxHighlighter, QTextCharFormat)
from PyQt6.QtWidgets import (QComboBox, QFrame, QLabel, QLayout, QMessageBox, QPlainTextEdit, QPushButton, QStyle,
                             QStyledItemDelegate)

from ..store import find_words
from ..templating import PATTERN, defaults, render_marked, variables
from . import theme
from .icons import icon, paint_icon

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


def units(text):
    """Length as Qt counts it: UTF-16 units, so an emoji is two."""
    return len(text.encode("utf-16-le", "surrogatepass")) // 2


def button(text, action, name="", picture=None):
    widget = QPushButton(text)
    widget.setObjectName(name)
    if picture:
        widget.setIcon(picture)
        widget.setIconSize(QSize(16, 16))
    widget.setAutoDefault(False)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.clicked.connect(lambda: action())
    return widget


def icon_button(picture, text, action, name="iconBtn"):
    """A square button without a caption; the text is its tooltip and accessible name."""
    widget = button("", action, name, picture)
    widget.setFixedSize(36, 36)
    widget.setToolTip(text)
    widget.setAccessibleName(text)
    return widget


def collection_box(names, current, hint):
    """Pick an existing collection or type a new one; empty means none."""
    box = QComboBox()
    box.setEditable(True)
    box.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
    box.addItems(["", *names])
    box.setCurrentText(current)
    box.lineEdit().setPlaceholderText(hint)
    box.lineEdit().setAcceptDrops(False)
    return box


def menu_button(text, menu, name="", picture=None):
    widget = button(text, lambda: None, name, picture)
    widget.setProperty("menu", "true")
    menu.setParent(widget, menu.windowFlags())
    widget.setMenu(menu)
    return widget


class FlowLayout(QLayout):
    """Puts widgets next to each other and continues on a new line when the width runs out."""

    def __init__(self, parent, gap=6):
        super().__init__(parent)
        self.items, self.gap = [], gap
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item):
        self.items.append(item)

    def count(self):
        return len(self.items)

    def itemAt(self, index):
        return self.items[index] if 0 <= index < len(self.items) else None

    def takeAt(self, index):
        return self.items.pop(index) if 0 <= index < len(self.items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self.arrange(QRect(0, 0, width, 0), move=False)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self.arrange(rect, move=True)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for item in self.items:
            size = size.expandedTo(item.minimumSize())
        return size

    def arrange(self, rect, move):
        """Place the items if move is set. Returns the height they need."""
        x, y, line = rect.left(), rect.top(), 0
        for item in self.items:
            size = item.sizeHint()
            if line and x + size.width() > rect.left() + rect.width():
                x, y, line = rect.left(), y + line + self.gap, 0
            if move:
                size.setWidth(min(size.width(), rect.width()))
                item.setGeometry(QRect(QPoint(x, y), size))
            x += size.width() + self.gap
            line = max(line, size.height())
        return y + line - rect.top()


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


def kind_icon(kind, dark):
    return icon(kind, theme.colors(dark)["muted"])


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
    """Marks the {{blanks}} that are still open, and the words being searched for."""

    def __init__(self, document, colors):
        super().__init__(document)
        self.words = []
        self.filled = []  # (start, end) of blanks that have a value, in UTF-16 units
        self.set_colors(colors)

    def set_colors(self, colors):
        self.format = QTextCharFormat()
        self.format.setBackground(QColor(colors["slot"]))
        self.format.setForeground(QColor(colors["slot_ink"]))
        self.format.setFontWeight(QFont.Weight.DemiBold)
        self.filled_format = QTextCharFormat()
        self.filled_format.setBackground(QColor(colors["filled"]))
        self.filled_format.setForeground(QColor(colors["filled_ink"]))
        self.match = QTextCharFormat()
        self.match.setBackground(QColor(colors["match"]))
        self.rehighlight()

    def set_words(self, words):
        if words != self.words:
            self.words = words
            self.rehighlight()

    def highlightBlock(self, text):
        offset, length = self.currentBlock().position(), units(text)
        for start, end in self.filled:
            start, end = max(0, start - offset), min(length, end - offset)
            if start < end:
                self.setFormat(start, end - start, self.filled_format)
        for match in PATTERN.finditer(text):
            self.setFormat(units(text[:match.start()]), units(match.group()), self.format)
        for start, end in find_words(text, self.words):
            self.setFormat(units(text[:start]), units(text[start:end]), self.match)


class PromptText(QPlainTextEdit):
    """Read-only text that grows with its content; the page scrolls, not the box."""

    def __init__(self, colors):
        super().__init__()
        self.setObjectName("promptText")
        self.setReadOnly(True)
        self.setTabChangesFocus(True)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.frame = 22  # padding and border from the stylesheet, plus a little room
        self.document().setDocumentMargin(0)
        self.highlighter = SlotHighlighter(self.document(), colors)
        self.document().documentLayout().documentSizeChanged.connect(lambda _: self.fit())

    def show_filled(self, text, values):
        """The text with its blanks filled in, and the filled places marked."""
        text, spans = render_marked(text.replace("\r\n", "\n").replace("\r", "\n"), values)
        self.highlighter.filled = [(units(text[:start]), units(text[:end])) for start, end in spans]
        self.setPlainText(text)

    def set_sheet(self, mono=False):
        """Show the text on a sheet of its own, in a fixed-width font for code."""
        self.frame = 38
        self.setProperty("sheet", "true")
        self.setProperty("mono", "true" if mono else "false")
        self.style().unpolish(self)
        self.style().polish(self)
        self.fit()

    def fit(self):
        lines = max(1, int(self.document().size().height()))
        height = lines * self.fontMetrics().lineSpacing() + 2 * int(self.document().documentMargin()) + self.frame
        if self.height() != height:
            self.setFixedHeight(height)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit()

    def wheelEvent(self, event):
        event.ignore()  # let the page scroll


class NavDelegate(QStyledItemDelegate):
    """Sidebar row: line icon, label and a quiet count on the right."""

    COUNT_ROLE = Qt.ItemDataRole.UserRole + 1
    ICON_ROLE = Qt.ItemDataRole.UserRole + 2
    GAP_ROLE = Qt.ItemDataRole.UserRole + 3  # free space above the row, to form groups
    HEIGHT = 32

    def __init__(self, parent, settings):
        super().__init__(parent)
        self.settings = settings

    def sizeHint(self, option, index):
        return QSize(180, self.HEIGHT + (index.data(self.GAP_ROLE) or 0))

    def paint(self, painter, option, index):
        c = theme.colors(self.settings.dark)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        focused = bool(option.state & QStyle.StateFlag.State_HasFocus)
        rect = option.rect.adjusted(0, 1 + (index.data(self.GAP_ROLE) or 0), 0, -1)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if selected or hovered or focused:
            painter.setPen(QColor(c["muted"]) if focused else Qt.PenStyle.NoPen)
            painter.setBrush(QColor(c["selected" if selected else "hover"]))
            painter.drawRoundedRect(QRectF(rect).adjusted(0.5, 0.5, -0.5, -0.5), 8, 8)

        left, right = rect.left() + 8, rect.right() - 8
        name = index.data(self.ICON_ROLE)
        if name:
            paint_icon(painter, name, c["ink" if selected else "muted"],
                       QRectF(left, rect.top() + (rect.height() - 16) / 2, 16, 16))
            left += 26

        count = index.data(self.COUNT_ROLE)
        if count:
            font = QFont(theme.BODY)
            font.setPointSizeF(8.5)
            painter.setFont(font)
            width = QFontMetrics(font).horizontalAdvance(str(count))
            painter.setPen(QColor(c["muted"]))
            painter.drawText(QRect(right - width, rect.top(), width + 1, rect.height()),
                             Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, str(count))
            right -= width + 8

        font = QFont(theme.BODY)
        font.setPointSizeF(9.5)
        painter.setFont(font)
        # A section without prompts steps back, so the ones in use are found faster.
        painter.setPen(QColor(c["ink" if selected else "muted" if count == 0 else "ink_soft"]))
        text = QFontMetrics(font).elidedText(index.data(Qt.ItemDataRole.DisplayRole) or "",
                                             Qt.TextElideMode.ElideRight, right - left)
        painter.drawText(QRect(left, rect.top(), right - left, rect.height()),
                         Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextSingleLine, text)
        painter.restore()


def about_text(prompt, t):
    """Model, collection and two tags on one line; the kind if there is nothing else to say."""
    names = " ".join(f"#{tag}" for tag in prompt.tags[:2])
    return "  ·  ".join(filter(None, (prompt.model, prompt.collection, names))) or t("kind_" + prompt.kind)


def preview_text(prompt, words):
    """One line about a prompt; while searching, the place where a word was found."""
    for text in (prompt.description, prompt.body, prompt.negative, prompt.notes, prompt.collection) if words else ():
        spans = find_words(text, words)
        if spans:
            found = spans[0][0]
            start = max(0, found - 30)
            if start:  # begin at a whole word
                start = text.find(" ", start, found) + 1 or found
            return ("… " if start else "") + " ".join(text[start:start + 270].split())
    return " ".join((prompt.description or prompt.body or prompt.negative)[:240].split())


class PromptDelegate(QStyledItemDelegate):
    """List row: cover or kind icon, title, one line of the text, then model and tags."""

    HEIGHT = 84
    TILE = 40

    def __init__(self, parent, settings):
        super().__init__(parent)
        self.settings = settings
        self.thumbnails = {}
        self.words = []

    def sizeHint(self, option, index):
        return QSize(240, self.HEIGHT)

    def thumbnail(self, path):
        if path not in self.thumbnails:
            self.thumbnails[path] = load_image(path, QSize(160, 160))
        return self.thumbnails[path]

    def draw_line(self, painter, rect, text, color, background):
        """One line of text with the search words marked."""
        metrics = painter.fontMetrics()
        text = metrics.elidedText(text, Qt.TextElideMode.ElideRight, max(20, rect.width()))
        for start, end in find_words(text, self.words):
            left = rect.left() + metrics.horizontalAdvance(text[:start])
            width = metrics.horizontalAdvance(text[:end]) + rect.left() - left
            painter.fillRect(QRect(left, rect.center().y() - metrics.height() // 2, width, metrics.height()),
                             QColor(background))
        painter.setPen(QColor(color))
        painter.drawText(rect, Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextSingleLine, text)

    def paint(self, painter, option, index):
        prompt = index.data(PROMPT_ROLE)
        c = theme.colors(self.settings.dark)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        row = option.rect

        painter.save()
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        focused = bool(option.state & QStyle.StateFlag.State_HasFocus)
        if selected or hovered or focused:
            painter.setPen(QColor(c["muted"]) if focused else Qt.PenStyle.NoPen)
            painter.setBrush(QColor(c["selected" if selected else "hover"]))
            painter.drawRoundedRect(QRectF(row).adjusted(8.5, 1.5, -8.5, -1.5), 10, 10)
        left, right = row.left() + 20, row.right() - 20

        place = QRectF(left, row.top() + 14, self.TILE, self.TILE)
        tile = QPainterPath()
        tile.addRoundedRect(place, 8, 8)
        picture = self.thumbnail(prompt.image_path) if prompt.image_path else None
        if picture:
            side = min(picture.width(), picture.height())  # the middle square, never stretched
            source = QRectF((picture.width() - side) / 2, (picture.height() - side) / 2, side, side)
            painter.save()
            painter.setClipPath(tile)
            painter.drawPixmap(place, picture, source)
            painter.restore()
        else:
            painter.fillPath(tile, QColor(c["surface" if selected or hovered else "raised"]))
            paint_icon(painter, prompt.kind, c["ink_soft"], place.adjusted(11, 11, -11, -11))
        left += self.TILE + 12

        title_right = right
        if prompt.favorite:
            paint_icon(painter, "favorite", c["ink_soft"], QRectF(right - 14, row.top() + 15, 14, 14), filled=True)
            title_right -= 22

        font = QFont(theme.BODY)
        font.setPointSizeF(9.5)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        self.draw_line(painter, QRect(left, row.top() + 12, title_right - left, 20),
                       prompt.title, c["ink"], c["match"])

        font.setWeight(QFont.Weight.Normal)
        painter.setFont(font)
        self.draw_line(painter, QRect(left, row.top() + 33, right - left, 18),
                       preview_text(prompt, self.words), c["ink_soft"], c["match"])

        font.setPointSizeF(8.5)
        painter.setFont(font)
        painter.setPen(QColor(c["muted"]))
        meta_right = right
        if prompt.use_count:
            used = f"{prompt.use_count}×"
            width = painter.fontMetrics().horizontalAdvance(used)
            painter.drawText(QRect(right - width, row.top() + 54, width + 1, 16),
                             Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, used)
            meta_right -= width + 12
        preset = defaults(prompt.body, prompt.negative)
        blanks = sum(name not in preset for name in variables(prompt.body, prompt.negative))
        if blanks:
            text = self.settings.t("blanks_open", n=blanks)
            width = painter.fontMetrics().horizontalAdvance(text) + 14
            pill = QRectF(meta_right - width, row.top() + 54, width, 17)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(c["slot"]))
            painter.drawRoundedRect(pill, 5, 5)
            painter.setPen(QColor(c["slot_ink"]))
            painter.drawText(pill, Qt.AlignmentFlag.AlignCenter, text)
            meta_right -= width + 12
        self.draw_line(painter, QRect(left, row.top() + 54, meta_right - left, 16),
                       about_text(prompt, self.settings.t), c["muted"], c["match"])
        painter.restore()
