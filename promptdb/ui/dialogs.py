"""Editor, history, backup and connection windows."""
import sqlite3
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QColor, QKeySequence, QShortcut, QTextCharFormat
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout,
                             QLineEdit, QListWidget, QPlainTextEdit, QTabWidget, QVBoxLayout, QWidget)

from .. import connect
from ..compare import diff
from ..covers import IMAGE_TYPES
from ..store import KINDS, NEGATIVE_KINDS, Store, list_backups
from . import theme
from .widgets import PromptText, SlotHighlighter, ask, button, collection_box, dropped_file, label, load_image, local_date, divider, kind_icon


class EditorDialog(QDialog):
    """Create or edit a prompt. Calls save(data) and closes when that succeeds."""

    def __init__(self, parent, settings, save, prompt=None, kind="chat", collections=(), collection=""):
        super().__init__(parent)
        t = self.t = settings.t
        self.save_action = save
        self.setWindowTitle(t("edit_title") if prompt else t("new_title"))
        self.resize(1000, 740)

        self.title = QLineEdit(prompt.title if prompt else "")
        self.title.setObjectName("titleField")
        self.kind = QComboBox()
        for key in KINDS:
            self.kind.addItem(kind_icon(key, settings.dark), t("kind_" + key), key)
        self.kind.setCurrentIndex(KINDS.index(prompt.kind if prompt else kind))
        self.description = QLineEdit(prompt.description if prompt else "")
        self.description.setPlaceholderText(t("h_description"))
        self.body = self._text(prompt.body if prompt else "")
        self.body.setPlaceholderText(t("h_body"))
        self.negative_label = label(t("negative"), "muted")
        self.negative = self._text(prompt.negative if prompt else "")
        self.negative.setMaximumHeight(110)
        self.highlighters = [SlotHighlighter(e.document(), theme.colors(settings.dark))
                             for e in (self.body, self.negative)]
        self.tags = QLineEdit(", ".join(prompt.tags) if prompt else "")
        self.tags.setPlaceholderText(t("h_tags"))
        self.model = QLineEdit(prompt.model if prompt else "")
        self.model.setPlaceholderText(t("h_model"))
        self.notes = self._text(prompt.notes if prompt else "")
        self.notes.setPlaceholderText(t("h_notes"))
        self.notes.setMinimumHeight(64)
        self.collection = collection_box(collections, prompt.collection if prompt else collection,
                                         t("h_collection"))
        self.image_path = prompt.image_path if prompt else ""
        self.image_name = label(name="muted")
        self.cover = label()
        self.remove_image = button(t("remove_image"), lambda: self.set_image(""), "ghost")
        self.problem = label(name="problem")

        def stack(box, name, widget, stretch=0):
            """A caption with its field underneath."""
            caption = name if isinstance(name, QWidget) else label(name, "muted")
            caption.setBuddy(widget)
            pair = QVBoxLayout()
            pair.setSpacing(4)
            pair.addWidget(caption)
            pair.addWidget(widget, 1)
            box.addLayout(pair, stretch)

        # What you write on the left, how it is filed on the right.
        text = QVBoxLayout()
        text.setContentsMargins(28, 24, 28, 20)
        text.setSpacing(14)
        stack(text, t("f_title"), self.title)
        stack(text, t("f_description"), self.description)
        stack(text, t("f_body"), self.body, 1)
        stack(text, self.negative_label, self.negative)

        side = QFrame()
        side.setObjectName("sidePanel")
        side.setFixedWidth(300)
        about = QVBoxLayout(side)
        about.setContentsMargins(20, 24, 20, 20)
        about.setSpacing(14)
        stack(about, t("f_kind"), self.kind)
        stack(about, t("f_tags"), self.tags)
        stack(about, t("f_collection"), self.collection)
        stack(about, t("f_model"), self.model)
        stack(about, t("f_notes"), self.notes, 1)
        about.addWidget(label(t("f_image"), "muted"))
        images = QHBoxLayout()
        images.setSpacing(4)
        images.addWidget(button(t("choose_image"), self.choose_image))
        images.addWidget(self.remove_image)
        images.addStretch()
        about.addLayout(images)
        about.addWidget(self.cover)
        about.addWidget(self.image_name)

        columns = QHBoxLayout()
        columns.setSpacing(0)
        columns.addLayout(text, 1)
        columns.addWidget(side)

        actions = QHBoxLayout()
        actions.setContentsMargins(28, 12, 20, 12)
        actions.setSpacing(8)
        actions.addWidget(self.problem, 1)
        actions.addWidget(button(t("cancel"), self.reject))
        self.save_button = button(t("save"), self.submit, "primary")
        self.save_button.setToolTip("Ctrl+S")
        actions.addWidget(self.save_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(columns, 1)
        layout.addWidget(divider())
        layout.addLayout(actions)

        # The text fields would swallow a dropped file and insert its path.
        for field in (self.title, self.description, self.body, self.negative, self.tags, self.model, self.notes):
            field.setAcceptDrops(False)
        self.setAcceptDrops(True)
        self.kind.currentIndexChanged.connect(self.show_negative)
        self.show_negative()
        self.set_image(self.image_path)
        self.original = self.data()
        QShortcut(QKeySequence("Ctrl+S"), self, self.submit)
        QShortcut(QKeySequence("Ctrl+Return"), self, self.submit)
        self.title.setFocus()

    @staticmethod
    def _text(value):
        editor = QPlainTextEdit(value)
        editor.setTabChangesFocus(True)
        return editor

    def show_negative(self):
        # Text that is already there stays visible, so it is never kept or lost unseen.
        visible = self.kind.currentData() in NEGATIVE_KINDS or bool(self.negative.toPlainText())
        self.negative.setVisible(visible)
        self.negative_label.setVisible(visible)

    def choose_image(self):
        path, _ = QFileDialog.getOpenFileName(self, self.t("choose_image"), "",
                                              self.t("images") + f" ({' '.join('*' + kind for kind in IMAGE_TYPES)})")
        if path:
            self.set_image(path)

    def dragEnterEvent(self, event):
        if dropped_file(event, IMAGE_TYPES):
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.set_image(dropped_file(event, IMAGE_TYPES))
        event.acceptProposedAction()

    def set_image(self, path):
        self.image_path = path
        name = Path(path).name if path else self.t("no_image")
        self.image_name.setText(self.image_name.fontMetrics().elidedText(name, Qt.TextElideMode.ElideMiddle, 240))
        self.image_name.setToolTip(path)
        self.remove_image.setVisible(bool(path))
        picture = load_image(path, QSize(258, 130))
        if picture:
            self.cover.setPixmap(picture)
        self.cover.setVisible(bool(picture))

    def data(self):
        return {"title": self.title.text().strip(), "kind": self.kind.currentData(),
                "model": self.model.text().strip(),
                "description": self.description.text().strip(), "body": self.body.toPlainText(),
                "negative": self.negative.toPlainText(), "notes": self.notes.toPlainText(),
                "collection": self.collection.currentText().strip(), "tags": self.tags.text(), "image_path": self.image_path}

    def submit(self):
        data = self.data()
        if not data["title"]:
            self.problem.setText(self.t("need_title"))
            self.title.setFocus()
        elif not (data["body"].strip() or data["negative"].strip() or data["image_path"]):
            self.problem.setText(self.t("need_content"))
            self.body.setFocus()
        else:
            self.save_action(data)
            self.accept()

    def reject(self):
        # Esc, Cancel and the window's close button all arrive here.
        if self.data() == self.original or ask(self, self.t("discard"), self.t("discard_yes"),
                                               self.t("keep_editing")):
            super().reject()


def show_diff(editor, pieces, colors):
    editor.clear()
    cursor = editor.textCursor()
    for mark, text in pieces:
        style = QTextCharFormat()
        if mark == "-":
            style.setBackground(QColor(colors["danger_soft"]))
            style.setForeground(QColor(colors["danger"]))
            style.setFontStrikeOut(True)
        elif mark == "+":
            style.setBackground(QColor(colors["added_soft"]))
            style.setForeground(QColor(colors["added"]))
        cursor.insertText(text, style)
    editor.verticalScrollBar().setValue(0)


class HistoryDialog(QDialog):
    def __init__(self, parent, settings, prompt, versions, restore):
        super().__init__(parent)
        t = self.t = settings.t
        self.colors = theme.colors(settings.dark)
        self.prompt = prompt
        self.versions, self.restore_action = versions, restore
        self.setWindowTitle(t("history"))
        self.resize(780, 520)
        self.list = QListWidget()
        self.list.setObjectName("versions")
        self.list.setFixedWidth(210)
        self.list.addItems([local_date(v.saved_at, settings.language) for v in versions])
        self.name = label(name="subtitle", wrap=True)
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.compare = QCheckBox(t("compare"))
        self.compare.setChecked(True)
        self.compare.toggled.connect(lambda _: self.show_version(self.list.currentRow()))
        self.legend = label(t("compare_legend"), "muted", wrap=True)
        self.restore_button = button(t("restore"), self.restore, "primary")

        right = QVBoxLayout()
        right.setSpacing(12)
        right.addWidget(self.name)
        right.addWidget(self.compare)
        right.addWidget(self.legend)
        right.addWidget(self.preview, 1)
        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(button(t("close"), self.reject))
        actions.addWidget(self.restore_button)
        right.addLayout(actions)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 20, 24, 16)
        layout.setSpacing(16)
        layout.addWidget(self.list)
        layout.addLayout(right, 1)

        self.list.currentRowChanged.connect(self.show_version)
        if versions:
            self.list.setCurrentRow(0)
        else:
            self.list.hide()
            self.preview.hide()
            self.compare.hide()
            self.legend.hide()
            self.restore_button.hide()
            self.name.setText(t("history_empty"))

    def as_text(self, content):
        """Every field of a version, so a change in any of them is visible."""
        t = self.t
        fields = ((t("f_title"), content["title"]), (t("f_kind"), t("kind_" + content["kind"])),
                  (t("f_model"), content.get("model")), (t("f_description"), content["description"]),
                  (t("f_collection"), content.get("collection")),
                  (t("f_tags"), ", ".join(content["tags"])), (t("f_image"), content["image_path"]),
                  (t("f_body"), content["body"]), (t("negative"), content["negative"]),
                  (t("f_notes"), content.get("notes")))
        return "\n\n".join(f"{name}\n{value}" for name, value in fields if value)

    def show_version(self, row):
        content = self.versions[row].content
        self.name.setText(content["title"])
        comparing = self.compare.isChecked()
        self.legend.setVisible(comparing)
        old = self.as_text(content)
        pieces = diff(old, self.as_text(vars(self.prompt))) if comparing else [("=", old)]
        show_diff(self.preview, pieces, self.colors)

    def restore(self):
        self.restore_action(self.versions[self.list.currentRow()].id)
        self.accept()


class BackupDialog(QDialog):
    """Shows what is inside each backup and goes back to one."""

    def __init__(self, parent, settings, folder, restore):
        super().__init__(parent)
        t = self.t = settings.t
        self.restore_action, self.files = restore, list_backups(folder)
        self.setWindowTitle(t("backup_restore"))
        self.resize(720, 480)
        self.list = QListWidget()
        self.list.setObjectName("versions")
        self.list.setFixedWidth(210)
        self.list.addItems([local_date(self._moment(file), settings.language) for file in self.files])
        self.summary = label(name="subtitle", wrap=True)
        self.titles = QPlainTextEdit()
        self.titles.setReadOnly(True)
        self.restore_button = button(t("backup_use"), self.restore, "primary")

        right = QVBoxLayout()
        right.setSpacing(12)
        right.addWidget(self.summary)
        right.addWidget(self.titles, 1)
        right.addWidget(label(t("backup_hint"), "muted", wrap=True))
        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(button(t("close"), self.reject))
        actions.addWidget(self.restore_button)
        right.addLayout(actions)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 20, 24, 16)
        layout.setSpacing(16)
        layout.addWidget(self.list)
        layout.addLayout(right, 1)

        self.list.currentRowChanged.connect(self.show_backup)
        if self.files:
            self.list.setCurrentRow(0)
        else:
            self.list.hide()
            self.titles.hide()
            self.restore_button.hide()
            self.summary.setText(t("backup_none"))

    @staticmethod
    def _moment(file):
        try:
            return datetime.strptime(file.stem, "prompts-%Y%m%d-%H%M%S-%f").astimezone().isoformat()
        except ValueError:
            return file.stem

    def show_backup(self, row):
        try:
            with Store(self.files[row], readonly=True) as source:
                source.check()
                prompts = source.list(sort="title")
        except sqlite3.Error:
            self.summary.setText(self.t("backup_broken"))
            self.titles.clear()
            self.restore_button.setEnabled(False)
            return
        self.summary.setText(self.t("count", n=len(prompts)))
        self.titles.setPlainText("\n".join(p.title for p in prompts))
        self.restore_button.setEnabled(True)

    def restore(self):
        if ask(self, self.t("backup_ask"), self.t("backup_use"), self.t("cancel")):
            self.restore_action(self.files[self.list.currentRow()])
            self.accept()


class SimilarDialog(QDialog):
    """Groups of similar prompts. The user picks which one of a group stays."""

    def __init__(self, parent, settings, find, merge):
        super().__init__(parent)
        t = self.t = settings.t
        self.colors = theme.colors(settings.dark)
        self.find, self.merge_action, self.found = find, merge, []
        self.setWindowTitle(t("similar"))
        self.resize(860, 560)
        self.groups = QListWidget()
        self.groups.setObjectName("versions")
        self.groups.setFixedWidth(230)
        self.members = QListWidget()
        self.members.setObjectName("versions")
        self.members.setFixedHeight(130)
        self.summary = label(name="subtitle", wrap=True)
        self.legend = label(t("similar_legend"), "muted", wrap=True)
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.merge_button = button(t("similar_merge"), self.merge, "primary")

        right = QVBoxLayout()
        right.setSpacing(12)
        right.addWidget(self.summary)
        right.addWidget(self.members)
        right.addWidget(self.legend)
        right.addWidget(self.preview, 1)
        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(button(t("close"), self.reject))
        actions.addWidget(self.merge_button)
        right.addLayout(actions)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 20, 24, 16)
        layout.setSpacing(16)
        layout.addWidget(self.groups)
        layout.addLayout(right, 1)
        self.groups.currentRowChanged.connect(self.show_group)
        self.members.currentRowChanged.connect(self.show_member)
        self.reload()

    def reload(self):
        self.groups.blockSignals(True)
        self.groups.clear()
        self.found = self.find()
        self.groups.addItems([f"{group[0].title} ({len(group)})" for group in self.found])
        self.groups.blockSignals(False)
        for widget in (self.groups, self.members, self.legend, self.preview, self.merge_button):
            widget.setVisible(bool(self.found))
        self.summary.setText(self.t("similar_pick" if self.found else "similar_none"))
        if self.found:
            self.groups.setCurrentRow(0)
            self.show_group(0)

    def show_group(self, row):
        if row < 0:
            return
        self.members.blockSignals(True)
        self.members.clear()
        self.members.addItems([f"{p.title}    {self.t('kind_' + p.kind)}" for p in self.found[row]])
        self.members.setCurrentRow(0)
        self.members.blockSignals(False)
        self.show_member(0)

    def show_member(self, row):
        if row < 0:
            return
        group = self.found[self.groups.currentRow()]
        other = group[(row + 1) % len(group)]
        texts = [f"{p.title}\n\n{p.body}\n\n{p.negative}".strip() for p in (other, group[row])]
        show_diff(self.preview, diff(*texts), self.colors)

    def merge(self):
        group, row = self.found[self.groups.currentRow()], self.members.currentRow()
        if ask(self, self.t("similar_ask", n=len(group) - 1, title=group[row].title),
               self.t("similar_yes"), self.t("cancel")):
            self.merge_action(group[row], [p for i, p in enumerate(group) if i != row])
            self.reload()


class ConnectDialog(QDialog):
    def __init__(self, parent, settings):
        super().__init__(parent)
        t = self.t = settings.t
        self.setWindowTitle(t("connect"))
        self.setMinimumWidth(680)
        tabs = QTabWidget()
        for name, text, setup in (("Claude Code", t("connect_code"), connect.claude_code_command()),
                                  ("Claude Desktop", t("connect_desktop"), connect.json_config()),
                                  ("Cursor", t("connect_cursor"), connect.json_config()),
                                  (t("connect_generic_title"), t("connect_generic"), connect.json_config())):
            page = QWidget()
            box = QVBoxLayout(page)
            box.setContentsMargins(0, 16, 0, 0)
            box.setSpacing(12)
            box.addWidget(label(text, wrap=True))
            snippet = PromptText(theme.colors(settings.dark))
            snippet.setPlainText(setup)
            snippet.set_sheet(mono=True)
            box.addWidget(snippet)
            copy = button(t("copy_setup"), lambda: None, "primary")
            copy.clicked.connect(lambda _, s=setup, b=copy: self.copy(s, b))
            box.addWidget(copy, 0, Qt.AlignmentFlag.AlignLeft)
            box.addStretch()
            tabs.addTab(page, name)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 16)
        layout.setSpacing(16)
        layout.addWidget(label(t("connect_intro"), wrap=True))
        layout.addWidget(tabs, 1)
        layout.addWidget(label(t("connect_try"), "muted", wrap=True))
        layout.addWidget(button(t("close"), self.accept), 0, Qt.AlignmentFlag.AlignRight)

    def copy(self, text, source):
        QApplication.clipboard().setText(text)
        source.setText(self.t("copied"))
