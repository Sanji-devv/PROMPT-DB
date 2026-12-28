"""Editor, history and connection windows."""
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QKeySequence, QShortcut, QTextCharFormat
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QGridLayout, QHBoxLayout,
                             QLineEdit, QListWidget, QPlainTextEdit, QTabWidget, QVBoxLayout, QWidget)

from .. import connect
from ..compare import diff
from ..store import KINDS, NEGATIVE_KINDS
from . import theme
from .widgets import PromptText, SlotHighlighter, ask, button, dropped_file, label, local_date, swatch

IMAGE_TYPES = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp")


class EditorDialog(QDialog):
    """Create or edit a prompt. Calls save(data) and closes when that succeeds."""

    def __init__(self, parent, settings, save, prompt=None, kind="chat"):
        super().__init__(parent)
        t = self.t = settings.t
        self.save_action = save
        self.setWindowTitle(t("edit_title") if prompt else t("new_title"))
        self.resize(760, 680)

        self.title = QLineEdit(prompt.title if prompt else "")
        self.kind = QComboBox()
        for key in KINDS:
            self.kind.addItem(swatch(theme.KIND_COLORS[key]), t("kind_" + key), key)
        self.kind.setCurrentIndex(KINDS.index(prompt.kind if prompt else kind))
        self.description = QLineEdit(prompt.description if prompt else "")
        self.description.setPlaceholderText(t("h_description"))
        self.body = self._text(prompt.body if prompt else "")
        self.body.setPlaceholderText(t("h_body"))
        self.negative_label = label(t("negative"))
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
        self.notes.setMaximumHeight(84)
        self.image_path = prompt.image_path if prompt else ""
        self.image_name = label(name="muted")
        self.remove_image = button(t("remove_image"), lambda: self.set_image(""))
        self.problem = label(name="problem")

        images = QHBoxLayout()
        images.setSpacing(10)
        images.addWidget(button(t("choose_image"), self.choose_image))
        images.addWidget(self.remove_image)
        images.addWidget(self.image_name, 1)

        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(12)
        grid.setColumnStretch(1, 1)
        rows = [(label(t("f_title")), self.title), (label(t("f_kind")), self.kind),
                (label(t("f_model")), self.model),
                (label(t("f_description")), self.description), (label(t("f_body")), self.body),
                (self.negative_label, self.negative), (label(t("f_notes")), self.notes),
                (label(t("f_tags")), self.tags), (label(t("f_image")), images)]
        for row, (name, widget) in enumerate(rows):
            top = Qt.AlignmentFlag.AlignTop if isinstance(widget, QPlainTextEdit) else Qt.AlignmentFlag.AlignVCenter
            grid.addWidget(name, row, 0, top)
            if isinstance(widget, QHBoxLayout):
                grid.addLayout(widget, row, 1)
            else:
                name.setBuddy(widget)
                grid.addWidget(widget, row, 1)
        grid.setRowStretch(4, 1)

        actions = QHBoxLayout()
        actions.addWidget(self.problem, 1)
        actions.addWidget(button(t("cancel"), self.reject))
        self.save_button = button(t("save"), self.submit, "primary")
        actions.addWidget(self.save_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(18)
        layout.addLayout(grid, 1)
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
        self.image_name.setText(Path(path).name if path else self.t("no_image"))
        self.remove_image.setVisible(bool(path))

    def data(self):
        return {"title": self.title.text().strip(), "kind": self.kind.currentData(),
                "model": self.model.text().strip(),
                "description": self.description.text().strip(), "body": self.body.toPlainText(),
                "negative": self.negative.toPlainText(), "notes": self.notes.toPlainText(),
                "tags": self.tags.text(), "image_path": self.image_path}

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
        self.name = label(name="heading", wrap=True)
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.compare = QCheckBox(t("compare"))
        self.compare.setChecked(True)
        self.compare.toggled.connect(lambda _: self.show_version(self.list.currentRow()))
        self.legend = label(t("compare_legend"), "muted", wrap=True)
        self.restore_button = button(t("restore"), self.restore, "primary")

        right = QVBoxLayout()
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
        layout.setContentsMargins(20, 20, 20, 20)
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
        self.preview.clear()
        cursor = self.preview.textCursor()
        for mark, text in diff(old, self.as_text(vars(self.prompt))) if comparing else [("=", old)]:
            style = QTextCharFormat()
            if mark == "-":
                style.setBackground(QColor(self.colors["danger_soft"]))
                style.setForeground(QColor(self.colors["danger"]))
                style.setFontStrikeOut(True)
            elif mark == "+":
                style.setBackground(QColor(self.colors["added_soft"]))
                style.setForeground(QColor(self.colors["added"]))
            cursor.insertText(text, style)
        self.preview.verticalScrollBar().setValue(0)

    def restore(self):
        self.restore_action(self.versions[self.list.currentRow()].id)
        self.accept()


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
            snippet.set_mono(True)
            box.addWidget(snippet)
            copy = button(t("copy_setup"), lambda: None, "primary")
            copy.clicked.connect(lambda _, s=setup, b=copy: self.copy(s, b))
            box.addWidget(copy, 0, Qt.AlignmentFlag.AlignLeft)
            box.addStretch()
            tabs.addTab(page, name)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(16)
        layout.addWidget(label(t("connect_intro"), wrap=True))
        layout.addWidget(tabs, 1)
        layout.addWidget(label(t("connect_try"), "muted", wrap=True))
        layout.addWidget(button(t("close"), self.accept), 0, Qt.AlignmentFlag.AlignRight)

    def copy(self, text, source):
        QApplication.clipboard().setText(text)
        source.setText(self.t("copied"))
