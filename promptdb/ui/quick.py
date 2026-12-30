"""Small window over other programs: find a prompt, fill its blanks, copy it."""
from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QGuiApplication, QCursor
from PyQt6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
                             QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

from ..store import search_words
from ..templating import defaults, resolve, variables
from . import theme
from .icons import icon
from .widgets import PROMPT_ROLE, PromptDelegate, button, label

LIMIT = 50


class QuickWindow(QFrame):
    """copy(prompt, values) is called with the prompt the user picked."""

    def __init__(self, store, settings, blanks, copy):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowStaysOnTopHint)
        t = settings.t
        self.store, self.blanks, self.copy = store, blanks, copy
        self.prompt, self.fields = None, {}
        self.setObjectName("quick")
        self.setWindowTitle("PROMPT DB")
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        self.resize(620, 470)

        self.search = QLineEdit()
        self.search.addAction(icon("search", theme.colors(settings.dark)["muted"]),
                              QLineEdit.ActionPosition.LeadingPosition)
        self.search.setPlaceholderText(t("search"))
        self.search.setAccessibleName(t("search"))
        self.search.textChanged.connect(self.reload)
        self.search.returnPressed.connect(self.choose)
        self.search.installEventFilter(self)
        self.list = QListWidget()
        self.list.setMouseTracking(True)
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.delegate = PromptDelegate(self.list, settings)
        self.list.setItemDelegate(self.delegate)
        self.list.itemClicked.connect(lambda _: self.choose())
        self.empty = label(t("empty_search"), "empty")
        find = QWidget()
        box = QVBoxLayout(find)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(12)
        box.addWidget(self.search)
        box.addWidget(self.empty)
        box.addWidget(self.list, 1)
        box.addWidget(label(t("quick_hint"), "caption"))

        self.name = label(name="subtitle", wrap=True)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        fill = QWidget()
        box = QVBoxLayout(fill)
        box.setContentsMargins(4, 4, 4, 0)
        box.setSpacing(12)
        box.addWidget(self.name)
        box.addWidget(self.scroll, 1)
        actions = QHBoxLayout()
        actions.addWidget(label(t("quick_fill_hint"), "caption"), 1)
        actions.addWidget(button(t("copy"), self.finish, "primary"))
        box.addLayout(actions)

        self.pages = QStackedWidget()
        self.pages.addWidget(find)
        self.pages.addWidget(fill)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 12)
        layout.addWidget(self.pages)

    def open(self):
        self.pages.setCurrentIndex(0)
        self.search.clear()
        self.reload()
        area = (QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()).availableGeometry()
        self.move(area.center().x() - self.width() // 2, area.top() + area.height() // 5)
        self.show()
        self.raise_()
        self.activateWindow()
        self.search.setFocus()

    def reload(self):
        query = self.search.text()
        self.delegate.words = search_words(query)
        # Without a query the prompts used most are the likeliest choice.
        prompts = self.store.list(query, sort="used")[:LIMIT]
        self.list.clear()
        for prompt in prompts:
            item = QListWidgetItem()
            item.setData(PROMPT_ROLE, prompt)
            item.setData(Qt.ItemDataRole.AccessibleTextRole, prompt.title)
            self.list.addItem(item)
        self.list.setCurrentRow(0)
        self.empty.setVisible(not prompts)
        self.list.setVisible(bool(prompts))

    def choose(self):
        item = self.list.currentItem()
        if not item:
            return
        self.prompt = prompt = item.data(PROMPT_ROLE)
        texts = prompt.body or prompt.negative
        names, preset = variables(texts), defaults(texts)
        saved = self.blanks.get(prompt.id, {})
        self.fields = {}
        if not names:
            self.finish()
            return
        form = QWidget()
        form.setObjectName("quickForm")
        grid = QGridLayout(form)
        grid.setContentsMargins(0, 0, 8, 0)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(8)
        grid.setColumnStretch(1, 1)
        for row, name in enumerate(names):
            edit = self.fields[name] = QLineEdit(saved.get(name, ""))
            edit.setPlaceholderText(preset.get(name, f"{{{{{name}}}}}"))
            edit.returnPressed.connect(self.next_field)
            caption = label(name, "muted")
            caption.setBuddy(edit)
            grid.addWidget(caption, row, 0)
            grid.addWidget(edit, row, 1)
        grid.setRowStretch(len(names), 1)
        self.name.setText(prompt.title)
        self.scroll.setWidget(form)
        self.pages.setCurrentIndex(1)
        self.fields[names[0]].setFocus()

    def next_field(self):
        """Enter moves on; in the last field it copies."""
        edits = list(self.fields.values())
        position = edits.index(self.sender())
        if position + 1 < len(edits):
            edits[position + 1].setFocus()
            self.scroll.ensureWidgetVisible(edits[position + 1])
        else:
            self.finish()

    def finish(self):
        typed = {name: edit.text() for name, edit in self.fields.items()}
        if typed:
            self.blanks[self.prompt.id] = {**self.blanks.get(self.prompt.id, {}), **typed}
        self.hide()
        self.copy(self.prompt, resolve(typed, self.prompt.body, self.prompt.negative))

    def eventFilter(self, source, event):
        # The arrow keys move through the list while the cursor stays in the search box.
        if source is self.search and event.type() == QEvent.Type.KeyPress:
            step = {Qt.Key.Key_Down: 1, Qt.Key.Key_Up: -1}.get(event.key())
            if step and self.list.count():
                row = max(0, min(self.list.count() - 1, self.list.currentRow() + step))
                self.list.setCurrentRow(row)
                return True
        return super().eventFilter(source, event)

    def keyPressEvent(self, event):
        if event.key() != Qt.Key.Key_Escape:
            super().keyPressEvent(event)
        elif self.pages.currentIndex() == 1:
            self.pages.setCurrentIndex(0)
            self.search.setFocus()
        else:
            self.hide()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.ActivationChange and not self.isActiveWindow():
            self.hide()
