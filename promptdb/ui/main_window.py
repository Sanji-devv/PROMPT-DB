"""The main window: sections, prompt list, reading pane."""
import sqlite3
from dataclasses import replace
from pathlib import Path

from PyQt6.QtCore import QSize, Qt, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices, QKeySequence, QShortcut
from PyQt6.QtWidgets import (QApplication, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                             QListWidget, QListWidgetItem, QMainWindow, QMenu, QScrollArea, QSplitter,
                             QStackedWidget, QSystemTrayIcon, QVBoxLayout, QWidget)

from .. import bundle, covers, paths, portability
from ..samples import SAMPLES
from ..similar import similar_groups
from ..store import KINDS, SORTS, clean, clean_tags, fold, search_words
from ..templating import defaults, render, resolve, variables
from . import theme
from .dialogs import BackupDialog, ConnectDialog, EditorDialog, HistoryDialog, SimilarDialog
from .hotkey import NAME as HOTKEY
from .quick import QuickWindow
from .tray import Tray, app_icon
from .icons import icon
from .widgets import (PROMPT_ROLE, FlowLayout, NavDelegate, PromptDelegate, PromptText, ask, button, collection_box,
                      divider, dropped_file, icon_button, kind_icon, label, load_image, local_date, menu_button, tell)

FILTER_ROLE = Qt.ItemDataRole.UserRole
FORMAT_NAMES = {"md": "Markdown", "txt": "TXT"}
IMPORT_TYPES = (".json", ".db")
GROUP_GAP = 10  # between the groups of sections in the sidebar


def add_formats(menu, export):
    for fmt in portability.FORMATS:
        menu.addAction(FORMAT_NAMES.get(fmt, fmt.upper()), lambda f=fmt: export(f))


class DetailPane(QWidget):
    """Shows one prompt, with a field for each {{blank}}. The copy button stays in view."""

    def __init__(self, window, prompt):
        super().__init__()
        t, c = window.settings.t, theme.colors(window.settings.dark)
        self.window_, self.prompt, self.fields = window, prompt, {}
        self.progress = self.main_copy = None
        self.setObjectName("detailPane")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        page = QWidget()
        page.setObjectName("detailBody")
        scroll.setWidget(page)
        outer.addWidget(scroll, 1)
        outer.addWidget(self.build_actions(t, c))

        column = QWidget()
        column.setMaximumWidth(760)  # longer lines are hard to read
        sides = QHBoxLayout(page)
        sides.setContentsMargins(32, 24, 32, 32)
        sides.addWidget(column, 100)
        sides.addStretch(1)
        box = QVBoxLayout(column)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(8)

        head = QHBoxLayout()
        head.setSpacing(4)
        head.addWidget(label(prompt.title, "title", wrap=True, selectable=True), 1)
        top = Qt.AlignmentFlag.AlignTop
        if not prompt.deleted_at:
            star = icon("favorite", c["ink" if prompt.favorite else "muted"], filled=prompt.favorite)
            head.addWidget(icon_button(star, t("favorite_remove" if prompt.favorite else "favorite_add"),
                                       window.toggle_favorite), 0, top)
        menu = QMenu()
        if not prompt.deleted_at:
            menu.addAction(t("history"), window.show_history)
            menu.addAction(t("duplicate"), window.duplicate_prompt)
            menu.addSeparator()
        menu.addAction(t("delete_forever" if prompt.deleted_at else "delete"), window.delete_prompt)
        more = menu_button("", menu, "iconBtn", icon("more", c["muted"]))
        more.setFixedSize(36, 36)
        more.setToolTip(t("more_actions"))
        more.setAccessibleName(t("more_actions"))
        head.addWidget(more, 0, top)
        box.addLayout(head)
        box.addWidget(self.build_chips(t, c))
        if prompt.description:
            box.addSpacing(4)
            box.addWidget(label(prompt.description, "description", wrap=True, selectable=True))

        saved_values = window.blank_cache.get(prompt.id, {})
        names = variables(prompt.body, prompt.negative)
        preset = defaults(prompt.body, prompt.negative)
        if names:
            box.addSpacing(16)
            row = QHBoxLayout()
            row.addWidget(label(t("variables"), "heading"))
            self.progress = label(name="slotPill")
            row.addWidget(self.progress)
            row.addStretch()
            box.addLayout(row)
            grid = QGridLayout()
            grid.setHorizontalSpacing(16)
            grid.setVerticalSpacing(8)
            grid.setColumnStretch(1, 1)
            for row, name in enumerate(names):
                edit = self.fields[name] = QLineEdit(saved_values.get(name, ""))
                edit.setPlaceholderText(preset.get(name, f"{{{{{name}}}}}"))
                edit.textChanged.connect(lambda val, n=name: self._on_blank(n, val))
                caption = label(name, "muted")
                caption.setBuddy(edit)
                grid.addWidget(caption, row, 0)
                grid.addWidget(edit, row, 1)
            box.addLayout(grid)

        box.addSpacing(16)
        self.body = self.negative = self.notes = None
        if prompt.body:
            self.body = PromptText(c)
            self.body.setAccessibleName(t("f_body"))
            self.body.set_sheet(mono=prompt.kind == "code")
            box.addWidget(self.body)
        if prompt.negative:
            box.addSpacing(16)
            row = QHBoxLayout()
            row.addWidget(label(t("negative"), "heading"), 1)
            if prompt.body:  # otherwise the main button copies it
                row.addWidget(button(t("copy_negative"), window.copy_negative, "ghost"))
            box.addLayout(row)
            self.negative = PromptText(c)
            box.addWidget(self.negative)
        if prompt.notes:
            box.addSpacing(16)
            box.addWidget(label(t("notes"), "heading"))
            self.notes = PromptText(c)
            self.notes.setPlainText(prompt.notes)
            box.addWidget(self.notes)
        picture = load_image(prompt.image_path, QSize(520, 420))
        if picture:
            box.addSpacing(16)
            image = label()
            image.setPixmap(picture)
            box.addWidget(image)
        elif prompt.image_path:
            box.addSpacing(16)
            box.addWidget(label(t("image_missing", path=prompt.image_path), "muted", wrap=True, selectable=True))
        box.addSpacing(24)
        self.meta = label(name="caption", wrap=True)
        box.addWidget(self.meta)
        box.addStretch()
        self.copied_timer = QTimer(self, singleShot=True, interval=1600)
        self.copied_timer.timeout.connect(self._copied_over)
        self.show_usage(prompt)
        self.refresh()

    def build_chips(self, t, c):
        """Kind, collection and tags; a click shows every prompt that shares it."""
        window, prompt = self.window_, self.prompt
        row = QWidget()
        flow = FlowLayout(row)

        def chip(text, picture=None, **only):
            # A single & would be taken as the sign for a keyboard shortcut.
            widget = button(text.replace("&", "&&"), lambda: window.show_only(**only), "chip", picture)
            widget.setToolTip(t("show_only"))
            widget.setEnabled(not prompt.deleted_at)
            flow.addWidget(widget)
        chip(t("kind_" + prompt.kind), icon(prompt.kind, c["ink_soft"]), section=("kind", prompt.kind))
        if prompt.collection:
            chip(prompt.collection, icon("archive", c["ink_soft"]), collection=prompt.collection)
        for tag in prompt.tags:
            chip(f"#{tag}", tag=tag)
        if prompt.model:
            flow.addWidget(label(prompt.model, "chipText", selectable=True))
        return row

    def build_actions(self, t, c):
        window, prompt = self.window_, self.prompt
        bar = QFrame()
        bar.setObjectName("actionBar")
        actions = QHBoxLayout(bar)
        actions.setContentsMargins(32, 12, 32, 12)
        actions.setSpacing(8)
        picture = icon("copy", c["on_accent"])
        if prompt.body:
            self.main_copy = button(t("copy"), window.copy_prompt, "primary", picture)
            self.main_copy.setToolTip("Ctrl+Shift+C")
            actions.addWidget(self.main_copy)
        elif prompt.negative:
            actions.addWidget(button(t("copy_negative"), window.copy_negative, "primary", picture))
        if prompt.body and prompt.negative:
            actions.addWidget(button(t("copy_all"), window.copy_all))
        if prompt.deleted_at:
            actions.addWidget(button(t("trash_restore"), window.untrash_selected))
        else:
            actions.addWidget(button(t("edit"), window.edit_prompt, "ghost"))
        actions.addStretch()
        return bar

    def show_copied(self):
        """The copy button itself confirms for a moment, where the user is looking."""
        if not self.main_copy:
            return
        t, c = self.window_.settings.t, theme.colors(self.window_.settings.dark)
        self.main_copy.setMinimumWidth(self.main_copy.width())  # do not jump
        self.main_copy.setText(t("copied"))
        self.main_copy.setIcon(icon("check", c["on_accent"]))
        self.copied_timer.start()

    def _copied_over(self):
        t, c = self.window_.settings.t, theme.colors(self.window_.settings.dark)
        self.main_copy.setText(t("copy"))
        self.main_copy.setIcon(icon("copy", c["on_accent"]))

    def show_usage(self, prompt):
        """Dates and counts; copying changes only these, so the page can stay where it is."""
        t, language = self.window_.settings.t, self.window_.settings.language
        self.prompt = prompt
        parts = [t("changed", date=local_date(prompt.updated_at, language))]
        if prompt.use_count:
            parts.append(t("used_count", n=prompt.use_count))
        if prompt.last_used_at:
            parts.append(t("last_used", date=local_date(prompt.last_used_at, language)))
        self.meta.setText("  ·  ".join(parts))

    def _on_blank(self, name, value):
        self.window_.blank_cache.setdefault(self.prompt.id, {})[name] = value
        self.refresh()

    def values(self):
        typed = {name: edit.text() for name, edit in self.fields.items()}
        return resolve(typed, self.prompt.body, self.prompt.negative)

    def set_words(self, words):
        for field in (self.body, self.negative, self.notes):
            if field:
                field.highlighter.set_words(words)

    def missing(self, text):
        filled = self.values()
        return [name for name in variables(text) if name not in filled]

    def refresh(self):
        if self.body:
            self.body.show_filled(self.prompt.body, self.values())
        if self.negative:
            self.negative.show_filled(self.prompt.negative, self.values())
        if self.progress:
            t = self.window_.settings.t
            left = len(self.fields.keys() - self.values().keys())
            self.progress.setText(t("blanks_left", n=left) if left else t("blanks_done"))
            self.progress.setProperty("open", "true" if left else "false")
            self.progress.style().unpolish(self.progress)
            self.progress.style().polish(self.progress)


class EmptyPane(QWidget):
    """Shown while no prompt is selected: what to do next, and the keys for it."""

    def __init__(self, window):
        super().__init__()
        t = window.settings.t
        box = QVBoxLayout(self)
        box.setSpacing(16)
        box.addStretch()
        middle = Qt.AlignmentFlag.AlignHCenter
        mark = QLabel()
        mark.setPixmap(app_icon().pixmap(QSize(64, 64), window.devicePixelRatioF()))
        box.addWidget(mark, 0, middle)
        box.addWidget(label(t("empty_detail"), "empty"), 0, middle)
        keys = QWidget()
        grid = QGridLayout(keys)
        grid.setHorizontalSpacing(24)
        grid.setVerticalSpacing(8)
        for row, (text, key) in enumerate(((t("new"), "Ctrl N"), (t("search"), "Ctrl K"))):
            grid.addWidget(label(text, "muted"), row, 0)
            grid.addWidget(label(key, "keycap"), row, 1, Qt.AlignmentFlag.AlignRight)
        box.addWidget(keys, 0, middle)
        box.addStretch()


class BulkPane(QWidget):
    """Actions for several selected prompts at once."""

    def __init__(self, window):
        super().__init__()
        t = window.settings.t
        self.t, self.window_, self.trashed = t, window, window.in_trash
        self.setObjectName("detailBody")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        box = QVBoxLayout(self)
        box.setContentsMargins(32, 24, 32, 32)
        box.setSpacing(16)
        self.heading = label(name="title", wrap=True)
        box.addWidget(self.heading)
        box.addWidget(label(t("bulk_trash_hint" if self.trashed else "bulk_hint"), "muted", wrap=True))
        box.addWidget(divider())
        if self.trashed:
            actions = QHBoxLayout()
            actions.addWidget(button(t("trash_restore"), window.untrash_selected, "primary"))
            actions.addStretch()
            actions.addWidget(button(t("delete_forever"), window.delete_prompt, "danger"))
            box.addLayout(actions)
            box.addStretch()
            return

        self.tags = QLineEdit()
        self.tags.setPlaceholderText(t("h_tags"))
        self.tags.returnPressed.connect(self.add_tags)
        self.kind = QComboBox()
        for key in KINDS:
            self.kind.addItem(kind_icon(key, window.settings.dark), t("kind_" + key), key)
        menu = QMenu()
        add_formats(menu, window.export_selected)
        export = menu_button(t("export"), menu)
        self.collection = collection_box(window.store.collection_counts(), "", t("h_collection"))

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        grid.setColumnStretch(1, 1)
        rows = (
            (t("f_tags"), self.tags, (button(t("bulk_add"), self.add_tags), button(t("bulk_remove"), self.remove_tags))),
            (t("f_kind"), self.kind, (button(t("bulk_apply"), self.apply_kind),)),
            (t("f_collection"), self.collection, (button(t("bulk_apply"), self.apply_collection),)),
        )
        for row, (name, field, buttons) in enumerate(rows):
            caption = label(name, "muted")
            caption.setBuddy(field)
            grid.addWidget(caption, row, 0)
            grid.addWidget(field, row, 1)
            for column, each in enumerate(buttons, 2):
                grid.addWidget(each, row, column)
        box.addLayout(grid)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        actions.addWidget(button(t("bulk_copy"), window.copy_selected, "primary"))
        actions.addWidget(button(t("favorite_add"), lambda: window.change_selected(lambda p: {"favorite": True})))
        actions.addWidget(button(t("favorite_remove"), lambda: window.change_selected(lambda p: {"favorite": False})))
        actions.addWidget(export)
        actions.addStretch()
        actions.addWidget(button(t("delete"), window.delete_prompt, "danger"))
        box.addLayout(actions)
        box.addStretch()

    def show_count(self, count):
        self.heading.setText(self.t("bulk_title", n=count))

    def typed_tags(self):
        tags = clean_tags(self.tags.text())
        if not tags:
            self.tags.setFocus()
        return tags

    def add_tags(self):
        tags = self.typed_tags()
        if tags:
            self.window_.change_selected(lambda p: {"tags": p.tags + tags})
            self.tags.clear()

    def remove_tags(self):
        gone = {fold(tag) for tag in self.typed_tags()}
        if gone:
            self.window_.change_selected(lambda p: {"tags": [x for x in p.tags if fold(x) not in gone]})
            self.tags.clear()

    def apply_kind(self):
        kind = self.kind.currentData()
        self.window_.change_selected(lambda p: {"kind": kind})

    def apply_collection(self):
        name = self.collection.currentText()
        self.window_.change_selected(lambda p: {"collection": name})


class MainWindow(QMainWindow):
    def __init__(self, store, settings):
        super().__init__()
        self.store, self.settings = store, settings
        saved_section = settings.get("section", ["all", None])
        self.section = tuple(saved_section) if isinstance(saved_section, list) and len(saved_section) == 2 else ("all", None)
        if self.section[0] == "kind" and self.section[1] not in KINDS:
            self.section = ("all", None)
        self.collection = settings.get("collection")  # None shows all of them
        saved_sort = settings.get("sort", "updated")
        self.sort = saved_sort if saved_sort in SORTS else "updated"
        self.tags, self.query = [], ""
        self.selected = None  # the prompt being read
        self.marked = set()  # ids, when several prompts are selected
        self.setAcceptDrops(True)
        self.blank_cache = {}
        self.quick = None
        self.quitting = False
        self.setWindowIcon(app_icon())
        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            # From here on quit() ends the program, not the last window closing.
            QApplication.instance().setQuitOnLastWindowClosed(False)
            QApplication.instance().commitDataRequest.connect(self.allow_quit)
            self.tray = Tray(self)
            self.tray.show()
        self.setWindowTitle("PROMPT DB")
        self.setMinimumSize(980, 640)
        size = settings.get("window_size", [1320, 820])
        if isinstance(size, list) and len(size) == 2:
            self.resize(max(980, int(size[0])), max(640, int(size[1])))
        else:
            self.resize(1320, 820)

        self.search_timer = QTimer(self, singleShot=True, interval=140)
        self.search_timer.timeout.connect(self.reload_list)
        self.notice_timer = QTimer(self, singleShot=True, interval=4000)
        self.notice_timer.timeout.connect(self._hide_notice)
        for keys, action in (("Ctrl+N", self.new_prompt),
                             ("Ctrl+Q", self.quit),
                             ("Ctrl+F", lambda: self.search.setFocus()),
                             ("Ctrl+K", lambda: self.search.setFocus()),
                             ("Ctrl+E", self.edit_prompt),
                             ("Ctrl+Shift+C", self.copy_prompt),
                             ("Ctrl+Shift+N", self.copy_negative)):
            QShortcut(QKeySequence(keys), self, action)
        self.build()

    # --- building the window ---

    def build(self):
        """(Re)create everything; also used after a theme or language change."""
        theme.apply(QApplication.instance(), self.settings.dark)
        old = getattr(self, "splitter", None)
        saved_sizes = self.settings.get("splitter_sizes", [230, 390, 700])
        sizes = old.sizes() if old else (saved_sizes if isinstance(saved_sizes, list) and len(saved_sizes) == 3 else [230, 390, 700])
        self.splitter = QSplitter()
        self.splitter.setHandleWidth(1)
        self.splitter.setChildrenCollapsible(False)
        for pane in (self.build_sidebar(), self.build_list(), self.build_detail()):
            self.splitter.addWidget(pane)
        self.splitter.setStretchFactor(2, 1)
        self.splitter.setSizes(sizes)
        self.setCentralWidget(self.splitter)
        self.reload()

    def build_sidebar(self):
        t, muted = self.settings.t, theme.colors(self.settings.dark)["muted"]
        pane = QWidget()
        pane.setObjectName("sidebar")
        pane.setMinimumWidth(228)
        box = QVBoxLayout(pane)
        box.setContentsMargins(12, 16, 12, 12)
        box.setSpacing(4)

        brand = QHBoxLayout()
        brand.setContentsMargins(8, 4, 0, 12)
        brand.setSpacing(10)
        mark = QLabel()
        mark.setPixmap(app_icon().pixmap(QSize(28, 28), self.devicePixelRatioF()))
        wordmark = label("PROMPT DB", "wordmark")
        wordmark.setToolTip(t("tagline"))
        brand.addWidget(mark)
        brand.addWidget(wordmark, 1)
        box.addLayout(brand)

        self.collections = QComboBox()
        self.collections.setAccessibleName(t("f_collection"))
        self.collections.setToolTip(t("collections_tip"))
        self.collections.currentIndexChanged.connect(self.choose_collection)
        box.addWidget(self.collections)
        box.addSpacing(4)

        self.sections = QListWidget()
        self.sections.setObjectName("sections")
        self.sections.setMouseTracking(True)
        self.sections.setItemDelegate(NavDelegate(self.sections, self.settings))
        self.sections.setAccessibleName(t("f_kind"))
        self.sections.currentItemChanged.connect(self.choose_section)
        self.sections.setFixedHeight((len(KINDS) + 3) * NavDelegate.HEIGHT + 2 * GROUP_GAP + 4)
        box.addWidget(self.sections)

        self.tags_title = label(t("tags"), "heading")
        self.tags_title.setContentsMargins(8, 16, 0, 4)
        box.addWidget(self.tags_title)
        self.tag_list = QListWidget()
        self.tag_list.setObjectName("sections")
        self.tag_list.setMouseTracking(True)
        self.tag_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tag_list.setItemDelegate(NavDelegate(self.tag_list, self.settings))
        self.tag_list.setAccessibleName(t("tags"))
        self.tag_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        self.tag_list.setToolTip(t("tags_tip"))
        self.tag_list.itemSelectionChanged.connect(self.choose_tags)
        box.addWidget(self.tag_list, 100)
        box.addStretch(1)  # takes the free space when there are no tags

        box.addWidget(divider())
        box.addWidget(button(t("connect"), lambda: ConnectDialog(self, self.settings).exec(), "sidebarBtn",
                             icon("connect", muted)))
        menu = QMenu()
        menu.addAction(t("quick", shortcut=HOTKEY), self.open_quick)
        menu.addSeparator()
        menu.addAction(t("import"), self.import_file)
        export = menu.addMenu(t("export"))
        add_formats(export, self.export_file)
        menu.addSeparator()
        menu.addAction(t("backup_now"), self.backup_now)
        menu.addAction(t("backup_restore"), self.show_backups)
        menu.addAction(t("backups"), self.open_backups)
        menu.addSeparator()
        menu.addAction(t("bundle_save"), self.save_bundle)
        menu.addAction(t("bundle_load"), self.load_bundle)
        menu.addSeparator()
        menu.addAction(t("similar"), self.show_similar)
        menu.addAction(t("samples"), self.add_samples)
        if self.tray:
            menu.addSeparator()
            stay = menu.addAction(t("tray_stay"))
            stay.setCheckable(True)
            stay.setChecked(bool(self.settings.get("tray")))
            stay.toggled.connect(lambda on: self.settings.set("tray", on))
        menu.addAction(t("quit"), self.quit)
        archive = menu_button(t("more"), menu, "sidebarBtn", icon("archive", muted))
        row = QHBoxLayout()
        row.setSpacing(4)
        row.addWidget(archive, 1)
        language = button("EN" if self.settings.language == "tr" else "TR", self.switch_language, "iconBtn")
        language.setFixedSize(36, 36)
        row.addWidget(language)
        row.addWidget(icon_button(icon("sun" if self.settings.dark else "moon", muted),
                                  t("light" if self.settings.dark else "dark"), self.switch_theme))
        box.addLayout(row)
        return pane

    def build_list(self):
        t, c = self.settings.t, theme.colors(self.settings.dark)
        pane = QWidget()
        pane.setObjectName("listPane")
        pane.setMinimumWidth(320)
        box = QVBoxLayout(pane)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(0)
        top = QVBoxLayout()
        top.setContentsMargins(16, 16, 16, 8)
        top.setSpacing(8)
        self.search = QLineEdit(self.query)
        self.search.addAction(icon("search", c["muted"]), QLineEdit.ActionPosition.LeadingPosition)
        self.search.setPlaceholderText(t("search"))
        self.search.setClearButtonEnabled(True)
        self.search.setToolTip(t("search_tip"))
        self.search.setAccessibleName(t("search"))
        self.search.textChanged.connect(self.on_search)
        keycap = label("Ctrl K", "keycap")
        keycap.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        keycap.setVisible(not self.query)
        self.search.textChanged.connect(lambda text: keycap.setVisible(not text))
        inside = QHBoxLayout(self.search)
        inside.setContentsMargins(0, 0, 8, 0)
        inside.addStretch()
        inside.addWidget(keycap)
        first = QHBoxLayout()
        first.addWidget(self.search, 1)
        first.setSpacing(8)
        first.addWidget(icon_button(icon("plus", c["on_accent"]), f"{t('new')} (Ctrl+N)", self.new_prompt, "primaryIcon"))
        top.addLayout(first)
        second = QHBoxLayout()
        self.count = label(name="muted")
        second.addWidget(self.count, 1)
        self.sorting = QComboBox()
        self.sorting.setObjectName("flat")
        for key in SORTS:
            self.sorting.addItem(t("sort_" + key), key)
        self.sorting.setCurrentIndex(SORTS.index(self.sort))
        self.sorting.setToolTip(t("sort_tip"))
        self.sorting.setAccessibleName(t("sort_tip"))
        self.sorting.currentIndexChanged.connect(self.on_sort)
        second.addWidget(self.sorting)
        top.addLayout(second)
        box.addLayout(top)

        self.list = QListWidget()
        self.list.setMouseTracking(True)
        self.list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.delegate = PromptDelegate(self.list, self.settings)
        self.list.setItemDelegate(self.delegate)
        self.list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.list.itemSelectionChanged.connect(self.on_select)
        self.list.itemActivated.connect(lambda _: self.edit_prompt())
        self.list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list.customContextMenuRequested.connect(self.open_list_menu)
        QShortcut(QKeySequence("Delete"), self.list, self.delete_prompt,
                  context=Qt.ShortcutContext.WidgetShortcut)
        self.empty_list = label(name="empty", wrap=True)
        self.empty_list.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.clear_filters_btn = button(t("clear_filters"), self.clear_filters)
        self.clear_filters_btn.setToolTip(t("clear_filters_tip"))
        empty_page = QWidget()
        empty_box = QVBoxLayout(empty_page)
        empty_box.setContentsMargins(16, 24, 16, 0)
        empty_box.setSpacing(12)
        empty_box.addWidget(self.empty_list)
        empty_box.addWidget(self.clear_filters_btn, 0, Qt.AlignmentFlag.AlignLeft)
        self.first_btn = button(t("new"), self.new_prompt, "primary")
        empty_box.addWidget(self.first_btn, 0, Qt.AlignmentFlag.AlignLeft)
        self.samples_btn = button(t("samples"), self.add_samples)
        empty_box.addWidget(self.samples_btn, 0, Qt.AlignmentFlag.AlignLeft)
        empty_box.addStretch()
        self.list_stack = QStackedWidget()
        self.list_stack.addWidget(self.list)
        self.list_stack.addWidget(empty_page)
        box.addWidget(self.list_stack, 1)
        self.notice = label(name="noticeBar", wrap=True)
        self.notice.setContentsMargins(16, 8, 16, 8)
        self.notice.setVisible(False)
        box.addWidget(self.notice)
        return pane

    def build_detail(self):
        self.detail_holder = QWidget()
        self.detail_holder.setObjectName("detailPane")
        self.detail_holder.setMinimumWidth(400)
        QVBoxLayout(self.detail_holder).setContentsMargins(0, 0, 0, 0)
        self.detail = None
        return self.detail_holder

    # --- showing data ---

    def reload(self):
        self.reload_sections()
        self.reload_list()

    def reload_sections(self):
        t, names = self.settings.t, self.store.collection_counts()
        # The name may be stored in another spelling, or be gone.
        self.collection = next((n for n in names if self.collection and fold(n) == fold(self.collection)), None)
        self.collections.blockSignals(True)
        self.collections.clear()
        self.collections.addItem(t("collections_all"), None)
        for name, count in names.items():
            self.collections.addItem(f"{name} ({count})", name)
        self.collections.setCurrentIndex(list(names).index(self.collection) + 1 if self.collection else 0)
        self.collections.blockSignals(False)
        self.collections.setVisible(bool(names))

        kinds = self.store.kind_counts(self.collection)
        rows = [("all", None, t("all"), sum(kinds.values()), "all"),
                ("favorite", None, t("favorites"), len(self.store.list(favorite=True, collection=self.collection)), "favorite")]
        rows += [("kind", k, t("kind_" + k), kinds.get(k, 0), k) for k in KINDS]
        rows.append(("trash", None, t("trash"), len(self.store.list(trashed=True)), "trash"))
        self.sections.blockSignals(True)
        self.sections.clear()
        for group, value, text, count, picture in rows:
            item = QListWidgetItem(text)
            item.setData(FILTER_ROLE, (group, value))
            item.setData(NavDelegate.COUNT_ROLE, count)
            item.setData(NavDelegate.ICON_ROLE, picture)
            if value == KINDS[0] or group == "trash":
                item.setData(NavDelegate.GAP_ROLE, GROUP_GAP)
            self.sections.addItem(item)
            if (group, value) == tuple(self.section):
                self.sections.setCurrentItem(item)
        self.sections.blockSignals(False)

        tags = self.store.tag_counts(self.collection)
        self.tags = [tag for tag in self.tags if tag in tags]
        self.tag_list.blockSignals(True)
        self.tag_list.clear()
        for tag, count in tags.items():
            item = QListWidgetItem(f"#{tag}")
            item.setData(FILTER_ROLE, tag)
            item.setData(NavDelegate.COUNT_ROLE, count)
            self.tag_list.addItem(item)
            item.setSelected(tag in self.tags)
        self.tag_list.blockSignals(False)
        self.tags_title.setVisible(bool(tags))
        self.tag_list.setVisible(bool(tags))

    def reload_list(self):
        group, value = self.section
        prompts = self.store.list(self.query, value if group == "kind" else None, self.tags,
                                  group == "favorite", self.sort, self.in_trash,
                                  None if self.in_trash else self.collection)
        self.delegate.words = search_words(self.query)
        self.list.blockSignals(True)
        self.list.clear()
        current, marked = None, []
        for prompt in prompts:
            item = QListWidgetItem()
            item.setData(PROMPT_ROLE, prompt)
            item.setData(Qt.ItemDataRole.AccessibleTextRole, prompt.title)
            self.list.addItem(item)
            if prompt.id == self.selected:
                current = item
            if prompt.id in self.marked:
                marked.append(item)
        current = current or self.list.item(0)
        self.list.setCurrentItem(current)
        if len(marked) > 1:
            self.list.clearSelection()
            for item in marked:
                item.setSelected(True)
        self.list.blockSignals(False)
        if current:
            self.list.scrollToItem(current)
        self.count.setText(self.settings.t("count", n=len(prompts)))
        searching = bool(self.query.strip() or self.tags)
        filtered = searching or group != "all" or bool(self.collection)
        self.empty_list.setText(self.settings.t("empty_trash" if self.in_trash and not searching
                                                else "empty_search" if filtered else "empty_archive"))
        self.clear_filters_btn.setVisible(filtered)
        self.first_btn.setVisible(not filtered)
        self.samples_btn.setVisible(not filtered)
        self.list_stack.setCurrentIndex(0 if prompts else 1)
        self.on_select()

    def selected_prompts(self):
        """In the order of the list."""
        rows = sorted(self.list.row(item) for item in self.list.selectedItems())
        return [self.list.item(row).data(PROMPT_ROLE) for row in rows]

    def on_select(self):
        prompts = self.selected_prompts()
        self.marked = {p.id for p in prompts} if len(prompts) > 1 else set()
        if self.marked:
            if not isinstance(self.detail, BulkPane) or self.detail.trashed != self.in_trash:
                self.show_detail(BulkPane(self))
            self.detail.show_count(len(prompts))
        elif prompts:
            self.selected = prompts[0].id
            # Rebuilding an unchanged prompt would lose the scroll position.
            shown, prompt = self.prompt, prompts[0]
            if shown and replace(shown, use_count=prompt.use_count, last_used_at=prompt.last_used_at) == prompt:
                self.detail.show_usage(prompt)
            else:
                self.show_detail(DetailPane(self, prompt))
            self.detail.set_words(self.delegate.words)
        else:
            self.show_detail(EmptyPane(self))

    def show_detail(self, widget):
        if self.detail:
            self.detail.hide()
            self.detail.deleteLater()
        self.detail = widget
        self.detail_holder.layout().addWidget(widget)

    @property
    def in_trash(self):
        return self.section[0] == "trash"

    @property
    def prompt(self):
        return self.detail.prompt if isinstance(self.detail, DetailPane) else None

    def _hide_notice(self):
        self.notice.setText("")
        self.notice.setVisible(False)

    def say(self, text):
        self.notice.setText(text)
        self.notice.setVisible(True)
        self.notice_timer.start()

    # --- filters and appearance ---

    def choose_section(self, item, _previous=None):
        if item:
            self.section = tuple(item.data(FILTER_ROLE))
            self.settings.set("section", list(self.section))
            self.reload_list()

    def choose_collection(self):
        self.set_collection(self.collections.currentData())
        self.reload()

    def set_collection(self, name):
        self.collection = name
        self.settings.set("collection", name)

    def clear_filters(self):
        self.show_only()

    def show_only(self, section=("all", None), collection=None, tag=None):
        """Replace all filters with this one."""
        self.set_collection(collection)
        self.section, self.query = section, ""
        # The list may show another spelling of the same tag.
        self.tags = [name for name in self.store.tag_counts() if tag and fold(name) == fold(tag)]
        self.settings.set("section", list(section))
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self.reload()

    def choose_tags(self):
        self.tags = [item.data(FILTER_ROLE) for item in self.tag_list.selectedItems()]
        self.reload_list()

    def on_search(self, text):
        self.query = text
        self.search_timer.start()

    def on_sort(self):
        self.sort = self.sorting.currentData()
        self.settings.set("sort", self.sort)
        self.reload_list()

    def closeEvent(self, event):
        self.save_layout()
        if self.quick:
            self.quick.hide()
        if self.tray and self.settings.get("tray") and not self.quitting:
            event.ignore()
            self.hide()
            if not self.settings.get("tray_told"):
                self.settings.set("tray_told", True)
                self.tray.showMessage("PROMPT DB", self.settings.t("tray_told", shortcut=HOTKEY))
            return
        super().closeEvent(event)
        if self.tray and not self.quitting:  # quit() closes the window itself
            self.quitting = True
            self.tray.hide()
            QApplication.quit()

    def save_layout(self):
        if hasattr(self, "splitter"):
            self.settings.set("splitter_sizes", self.splitter.sizes())
        self.settings.set("window_maximized", self.isMaximized())
        if not self.isMaximized():
            self.settings.set("window_size", [self.width(), self.height()])

    def allow_quit(self, *_):
        """Windows is shutting down: do not hold it up by staying next to the clock."""
        self.quitting = True

    def quit(self):
        waiting = QApplication.activeModalWidget()
        if waiting:  # unsaved text may be open
            self.reveal()
            waiting.activateWindow()
            return
        self.save_layout()
        self.quitting = True
        if self.tray:
            self.tray.hide()
        QApplication.quit()

    def reveal(self):
        """Bring the window back from the tray or from being minimised."""
        self.show()
        self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)
        self.raise_()
        self.activateWindow()

    def open_list_menu(self, pos):
        item = self.list.itemAt(pos)
        if not item:
            return
        t = self.settings.t
        menu = QMenu(self)
        if self.in_trash:
            if not item.isSelected():
                self.list.setCurrentItem(item)
            menu.addAction(t("trash_restore"), self.untrash_selected)
            menu.addSeparator()
            menu.addAction(t("delete_forever"), self.delete_prompt)
            menu.exec(self.list.viewport().mapToGlobal(pos))
            return
        if self.marked and item.isSelected():
            menu.addAction(t("bulk_copy"), self.copy_selected)
            menu.addAction(t("favorite_add"), lambda: self.change_selected(lambda p: {"favorite": True}))
            add_formats(menu.addMenu(t("export")), self.export_selected)
            menu.addSeparator()
            menu.addAction(t("delete"), self.delete_prompt)
            menu.exec(self.list.viewport().mapToGlobal(pos))
            return
        self.list.setCurrentItem(item)
        prompt = item.data(PROMPT_ROLE)
        if prompt.body:
            menu.addAction(t("copy"), self.copy_prompt)
        if prompt.negative:
            menu.addAction(t("copy_negative"), self.copy_negative)
        if prompt.body and prompt.negative:
            menu.addAction(t("copy_all"), self.copy_all)
        menu.addSeparator()
        menu.addAction(t("favorite_remove" if prompt.favorite else "favorite_add"), self.toggle_favorite)
        menu.addAction(t("edit"), self.edit_prompt)
        menu.addAction(t("duplicate"), self.duplicate_prompt)
        menu.addAction(t("history"), self.show_history)
        menu.addSeparator()
        menu.addAction(t("delete"), self.delete_prompt)
        menu.exec(self.list.viewport().mapToGlobal(pos))

    def switch_theme(self):
        self.settings.set("is_dark_theme", not self.settings.dark)
        self.build()

    def switch_language(self):
        self.settings.set("language", "en" if self.settings.language == "tr" else "tr")
        self.build()

    # --- working with prompts ---

    def show_prompt(self, prompt):
        """Select a prompt, leaving filters that would hide it."""
        self.selected, self.marked = prompt.id, set()
        group, value = self.section
        visible = self.store.list(self.query, value if group == "kind" else None, self.tags, group == "favorite",
                                  trashed=self.in_trash, collection=None if self.in_trash else self.collection)
        if all(p.id != prompt.id for p in visible):
            self.section, self.tags, self.query = ("all", None), [], ""
            if self.collection and fold(prompt.collection) != fold(self.collection):
                self.set_collection(None)
            self.search.blockSignals(True)
            self.search.clear()
            self.search.blockSignals(False)
        self.reload()

    def after_save(self, prompt):
        covers.adopt(self.store, paths.image_dir())
        self.show_prompt(self.store.get(prompt.id))
        self.say(self.settings.t("saved"))

    def new_prompt(self):
        def save(data):
            self.after_save(self.store.create(data))
        kind = self.section[1] if self.section[0] == "kind" else "chat"
        EditorDialog(self, self.settings, save, kind=kind, collections=self.store.collection_counts(),
                     collection=self.collection or "").exec()

    def edit_prompt(self):
        prompt = self.prompt
        if not prompt or prompt.deleted_at:
            return

        def save(data):
            self.after_save(self.store.update(prompt.id, data))
        EditorDialog(self, self.settings, save, prompt, collections=self.store.collection_counts()).exec()

    def duplicate_prompt(self):
        data = portability.as_dict(self.prompt)
        for key in ("created_at", "updated_at", "favorite", "use_count", "last_used_at"):
            data.pop(key, None)
        data["title"] = self.settings.t("copy_suffix", title=self.prompt.title)
        self.show_prompt(self.store.create(data))

    def delete_prompt(self):
        """Move the selection to the trash; inside the trash, delete it for good."""
        prompts, t = self.selected_prompts(), self.settings.t
        if not prompts:
            return
        several, forever = len(prompts) > 1, self.in_trash
        key = ("bulk_" if several else "") + ("forever_ask" if forever else "delete_ask")
        if not ask(self, t(key, n=len(prompts), title=prompts[0].title),
                   t("delete_forever" if forever else "delete"), t("cancel")):
            return
        if forever:
            self.store.backup(paths.backup_dir())  # if this fails, nothing is deleted
        self.take_away(prompts, self.store.delete if forever else self.store.trash)
        self.say(t("deleted_forever" if forever else "deleted", n=len(prompts)))

    def untrash_selected(self):
        prompts = self.selected_prompts()
        self.take_away(prompts, self.store.untrash)
        self.say(self.settings.t("untrashed", n=len(prompts)))

    def take_away(self, prompts, action):
        """Run action(*ids) and continue with the nearest prompt left, not at the top of the list."""
        gone = {p.id for p in prompts}
        shown = [self.list.item(i).data(PROMPT_ROLE).id for i in range(self.list.count())]
        last = max(i for i, each in enumerate(shown) if each in gone)
        left = [i for i in shown[last + 1:] + shown[:last][::-1] if i not in gone]
        action(*gone)
        self.selected, self.marked = (left[0] if left else None), set()
        self.reload()

    def change_selected(self, change):
        """Apply change(prompt) -> data to every selected prompt."""
        prompts = self.selected_prompts()
        self.store.update_many({p.id: change(p) for p in prompts})
        self.reload()
        self.say(self.settings.t("bulk_changed", n=len(prompts)))

    def export_selected(self, fmt):
        self.export_file(fmt, self.selected_prompts())

    def toggle_favorite(self):
        self.store.set_favorite(self.prompt.id, not self.prompt.favorite)
        self.reload()

    def show_history(self):
        def restore(version_id):
            self.show_prompt(self.store.restore(version_id))
            self.say(self.settings.t("restored"))
        HistoryDialog(self, self.settings, self.prompt, self.store.versions(self.prompt.id), restore).exec()

    def copy_prompt(self):
        if self.prompt and self.prompt.body:
            self.copy_text(self.prompt.body)

    def copy_negative(self):
        if self.prompt and self.prompt.negative:
            self.copy_text(self.prompt.negative)

    def copy_all(self):
        if self.prompt and self.prompt.body and self.prompt.negative:
            combined = f"{self.prompt.body}\n\n{self.settings.t('negative')}:\n{self.prompt.negative}"
            self.copy_text(combined)

    def copy_text(self, text):
        QApplication.clipboard().setText(render(text, self.detail.values()))
        self.store.mark_used(self.prompt.id)
        missing = self.detail.missing(text)
        main = text == self.prompt.body
        self.reload_list()
        self.say_copied(missing)
        if main and isinstance(self.detail, DetailPane):
            self.detail.show_copied()

    def copy_selected(self):
        """All selected prompts as one text, each under its title."""
        parts, missing = [], []
        prompts = [p for p in self.selected_prompts() if p.body or p.negative]
        for prompt in prompts:
            values = resolve(self.blank_cache.get(prompt.id, {}), prompt.body, prompt.negative)
            text = "\n\n".join(filter(None, (
                f"# {prompt.title}", prompt.body,
                prompt.negative and f"{self.settings.t('negative')}:\n{prompt.negative}")))
            parts.append(render(text, values))
            missing += [name for name in variables(prompt.body, prompt.negative)
                        if name not in values and name not in missing]
        if parts:
            QApplication.clipboard().setText("\n\n".join(parts))
            self.store.mark_used(*(p.id for p in prompts))
            self.reload_list()
            self.say_copied(missing)

    def say_copied(self, missing):
        t = self.settings.t
        self.say(t("copied_missing", names=", ".join(missing)) if missing else t("copied"))

    def open_quick(self):
        waiting = QApplication.activeModalWidget()
        if waiting:  # an open editor or question comes first
            waiting.activateWindow()
            return
        if self.quick:
            self.quick.deleteLater()  # built again, so theme and language are always current
        self.quick = QuickWindow(self.store, self.settings, self.blank_cache, self.quick_copy)
        self.quick.open()

    def quick_copy(self, prompt, values):
        text = prompt.body or prompt.negative
        if not text:
            return
        QApplication.clipboard().setText(render(text, values))
        self.store.mark_used(prompt.id)
        self.reload_list()
        self.say_copied([name for name in variables(text) if name not in values])

    # --- files ---

    def import_file(self):
        t = self.settings.t
        path, _ = QFileDialog.getOpenFileName(self, t("import"), "", t("import_files"))
        if path:
            self.import_from(path)

    def import_from(self, path):
        t = self.settings.t
        try:
            items = portability.read_import_file(path)
        except (OSError, ValueError):
            tell(self, t("import_failed"))
            return
        fresh = portability.new_items(self.store, items)
        if not fresh:
            self.say(t("imported_none"))
            return
        lines = [t("import_new", n=len(fresh))]
        if len(items) > len(fresh):
            lines.append(t("import_known", n=len(items) - len(fresh)))
        twins = portability.same_titles(self.store, fresh)
        if twins:
            lines.append(t("import_twins", n=twins))
        if not ask(self, "\n".join(lines), t("import"), t("cancel"), default=True):
            return
        self.store.backup(paths.backup_dir())
        added = portability.import_prompts(self.store, fresh)
        covers.adopt(self.store, paths.image_dir())
        self.reload()
        self.say(t("imported", n=added))

    def dragEnterEvent(self, event):
        if dropped_file(event, IMPORT_TYPES):
            event.acceptProposedAction()

    def dropEvent(self, event):
        path = dropped_file(event, IMPORT_TYPES)
        event.acceptProposedAction()
        # Wait until the drag is over: Explorer hangs while a question is open.
        QTimer.singleShot(0, lambda: self.import_from(path))

    def export_file(self, fmt, prompts=None):
        t = self.settings.t
        path, _ = QFileDialog.getSaveFileName(self, t("export"), f"prompt-db.{fmt}", f"{fmt.upper()} (*.{fmt})")
        if not path:
            return
        prompts = prompts or self.store.list(sort="title")
        try:
            # Excel needs the BOM to read Turkish letters in a CSV.
            Path(path).write_text(portability.export(prompts, fmt), newline="\n",
                                  encoding="utf-8-sig" if fmt == "csv" else "utf-8")
        except OSError as error:
            tell(self, str(error))
            return
        self.say(t("exported", n=len(prompts)))

    def backup_now(self):
        try:
            target = self.store.backup(paths.backup_dir())
        except OSError as error:
            tell(self, str(error))
            return
        self.say(self.settings.t("backup_done", name=target.name))

    def save_bundle(self):
        t = self.settings.t
        path, _ = QFileDialog.getSaveFileName(self, t("bundle_save"), "prompt-db.zip", "ZIP (*.zip)")
        if not path:
            return
        try:
            bundle.save(self.store, path, paths.image_dir())
        except OSError as error:
            tell(self, str(error))
            return
        self.say(t("bundle_saved", name=Path(path).name))

    def load_bundle(self):
        t = self.settings.t
        path, _ = QFileDialog.getOpenFileName(self, t("bundle_load"), "", "ZIP (*.zip)")
        if not path or not ask(self, t("backup_ask"), t("backup_use"), t("cancel")):
            return
        try:
            bundle.load(self.store, path, paths.image_dir(), paths.backup_dir())
        except (OSError, ValueError, sqlite3.Error):
            tell(self, t("bundle_failed"))
            return
        self.after_restore()

    def show_similar(self):
        def merge(keep, others):
            self.store.merge(keep.id, [p.id for p in others])
            self.show_prompt(self.store.get(keep.id))
            self.say(self.settings.t("similar_merged", n=len(others)))
        SimilarDialog(self, self.settings, lambda: similar_groups(self.store.list()), merge).exec()

    def add_samples(self):
        items = [clean(item) for item in SAMPLES[self.settings.language]]
        added = portability.import_prompts(self.store, items)
        self.reload()
        self.say(self.settings.t("imported", n=added) if added else self.settings.t("samples_there"))

    def show_backups(self):
        BackupDialog(self, self.settings, paths.backup_dir(), self.restore_backup).exec()

    def restore_backup(self, path):
        self.store.restore_backup(path, paths.backup_dir())
        self.after_restore()

    def after_restore(self):
        covers.adopt(self.store, paths.image_dir())
        self.blank_cache.clear()  # ids may mean other prompts now
        self.selected, self.marked = None, set()
        self.reload()
        self.say(self.settings.t("backup_restored"))

    def open_backups(self):
        paths.backup_dir().mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(paths.backup_dir())))


