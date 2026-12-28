"""The main window: sections, prompt list, reading pane."""
from pathlib import Path

from PyQt6.QtCore import QSize, Qt, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices, QKeySequence, QShortcut
from PyQt6.QtWidgets import (QApplication, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLineEdit,
                             QListWidget, QListWidgetItem, QMainWindow, QMenu, QScrollArea, QSplitter,
                             QStackedWidget, QVBoxLayout, QWidget)

from .. import paths, portability
from ..store import KINDS, SORTS, clean_tags, fold
from ..templating import defaults, render, resolve, variables
from . import theme
from .dialogs import ConnectDialog, EditorDialog, HistoryDialog
from .widgets import (PROMPT_ROLE, NavDelegate, PromptDelegate, PromptText, ask, button, divider, dropped_file, label,
                      load_image, local_date, menu_button, swatch, tell)

FILTER_ROLE = Qt.ItemDataRole.UserRole
FORMAT_NAMES = {"md": "Markdown", "txt": "TXT"}
IMPORT_TYPES = (".json", ".db")


def add_formats(menu, export):
    for fmt in portability.FORMATS:
        menu.addAction(FORMAT_NAMES.get(fmt, fmt.upper()), lambda f=fmt: export(f))


class DetailPane(QScrollArea):
    """Shows one prompt, with a field for each {{blank}}."""

    def __init__(self, window, prompt):
        super().__init__()
        t, c = window.settings.t, theme.colors(window.settings.dark)
        self.window_, self.prompt, self.fields = window, prompt, {}
        self.setObjectName("detailPane")
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        page = QWidget()
        page.setObjectName("detailBody")
        self.setWidget(page)
        box = QVBoxLayout(page)
        box.setContentsMargins(36, 30, 36, 32)
        box.setSpacing(16)

        head = QHBoxLayout()
        head.setSpacing(12)
        head.addWidget(label(prompt.title, "title", wrap=True, selectable=True), 1)
        self.star = button("★" if prompt.favorite else "☆", window.toggle_favorite, "star")
        self.star.setToolTip(t("favorite_remove" if prompt.favorite else "favorite_add"))
        self.star.setAccessibleName(self.star.toolTip())
        head.addWidget(self.star, 0, Qt.AlignmentFlag.AlignTop)
        box.addLayout(head)

        about = QHBoxLayout()
        about.setSpacing(8)
        dot = QFrame()
        dot.setFixedSize(9, 9)
        dot.setStyleSheet(f"background: {theme.KIND_COLORS[prompt.kind]}; border-radius: 4px;")
        kind_pill = QFrame()
        kind_pill.setObjectName("pill")
        kp_layout = QHBoxLayout(kind_pill)
        kp_layout.setContentsMargins(8, 2, 10, 2)
        kp_layout.setSpacing(6)
        kp_layout.addWidget(dot)
        kp_layout.addWidget(label(t("kind_" + prompt.kind), "muted"))
        about.addWidget(kind_pill)
        if prompt.model:
            about.addWidget(label(prompt.model, "pill"))
        for tag in prompt.tags:
            about.addWidget(label(f"#{tag}", "tagPill"))
        about.addStretch(1)
        box.addLayout(about)
        if prompt.description:
            box.addWidget(label(prompt.description, "description", wrap=True, selectable=True))

        actions = QHBoxLayout()
        actions.setSpacing(8)
        if prompt.body:
            actions.addWidget(button(t("copy"), window.copy_prompt, "primary"))
        if prompt.negative:
            actions.addWidget(button(t("copy_negative"), window.copy_negative))
        if prompt.body and prompt.negative:
            actions.addWidget(button(t("copy_all"), window.copy_all))
        actions.addWidget(button(t("edit"), window.edit_prompt, "ghost"))
        actions.addStretch()
        box.addLayout(actions)
        box.addWidget(divider())

        saved_values = window.blank_cache.get(prompt.id, {})
        names = variables(prompt.body, prompt.negative)
        preset = defaults(prompt.body, prompt.negative)
        if names:
            var_card = QFrame()
            var_card.setObjectName("card")
            var_box = QVBoxLayout(var_card)
            var_box.setContentsMargins(16, 14, 16, 14)
            var_box.setSpacing(10)
            var_box.addWidget(label(t("variables"), "heading"))
            grid = QGridLayout()
            grid.setHorizontalSpacing(14)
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
            var_box.addLayout(grid)
            box.addWidget(var_card)

        self.body = self.negative = None
        if prompt.body:
            box.addWidget(label(t("f_body"), "heading"))
            self.body = PromptText(c)
            self.body.set_mono(prompt.kind == "code")
            box.addWidget(self.body)
        if prompt.negative:
            box.addWidget(label(t("negative"), "heading"))
            self.negative = PromptText(c)
            box.addWidget(self.negative)
        if prompt.notes:
            box.addWidget(label(t("notes"), "heading"))
            notes_box = PromptText(c)
            notes_box.setPlainText(prompt.notes)
            box.addWidget(notes_box)
        picture = load_image(prompt.image_path, QSize(520, 420))
        if picture:
            image = label()
            image.setPixmap(picture)
            box.addWidget(image)

        box.addWidget(divider())
        foot = QHBoxLayout()
        foot.setSpacing(8)
        foot.addWidget(button(t("history"), window.show_history, "ghost"))
        foot.addWidget(button(t("duplicate"), window.duplicate_prompt, "ghost"))
        foot.addStretch()
        foot.addWidget(button(t("delete"), window.delete_prompt, "danger"))
        box.addLayout(foot)
        meta_parts = [t("changed", date=local_date(prompt.updated_at, window.settings.language))]
        if prompt.use_count:
            meta_parts.append(t("used_count", n=prompt.use_count))
        if prompt.last_used_at:
            meta_parts.append(t("last_used", date=local_date(prompt.last_used_at, window.settings.language)))
        box.addWidget(label("  ·  ".join(meta_parts), "muted", wrap=True))
        box.addStretch()
        self.refresh()

    def _on_blank(self, name, value):
        self.window_.blank_cache.setdefault(self.prompt.id, {})[name] = value
        self.refresh()

    def values(self):
        typed = {name: edit.text() for name, edit in self.fields.items()}
        return resolve(typed, self.prompt.body, self.prompt.negative)

    def missing(self, text):
        filled = self.values()
        return [name for name in variables(text) if name not in filled]

    def refresh(self):
        if self.body:
            self.body.setPlainText(render(self.prompt.body, self.values()))
        if self.negative:
            self.negative.setPlainText(render(self.prompt.negative, self.values()))


class BulkPane(QWidget):
    """Actions for several selected prompts at once."""

    def __init__(self, window):
        super().__init__()
        t = window.settings.t
        self.t, self.window_ = t, window
        self.setObjectName("detailBody")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        box = QVBoxLayout(self)
        box.setContentsMargins(36, 30, 36, 32)
        box.setSpacing(16)
        self.heading = label(name="title", wrap=True)
        box.addWidget(self.heading)
        box.addWidget(label(t("bulk_hint"), "muted", wrap=True))
        box.addWidget(divider())

        self.tags = QLineEdit()
        self.tags.setPlaceholderText(t("h_tags"))
        self.tags.returnPressed.connect(self.add_tags)
        self.kind = QComboBox()
        for key in KINDS:
            self.kind.addItem(swatch(theme.KIND_COLORS[key]), t("kind_" + key), key)
        menu = QMenu()
        add_formats(menu, window.export_selected)
        export = menu_button(t("export"), menu)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        grid.setColumnStretch(1, 1)
        rows = (
            (t("f_tags"), self.tags, (button(t("bulk_add"), self.add_tags), button(t("bulk_remove"), self.remove_tags))),
            (t("f_kind"), self.kind, (button(t("bulk_apply"), self.apply_kind),)),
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


class MainWindow(QMainWindow):
    def __init__(self, store, settings):
        super().__init__()
        self.store, self.settings = store, settings
        saved_section = settings.get("section", ["all", None])
        self.section = tuple(saved_section) if isinstance(saved_section, list) and len(saved_section) == 2 else ("all", None)
        if self.section[0] == "kind" and self.section[1] not in KINDS:
            self.section = ("all", None)
        saved_sort = settings.get("sort", "updated")
        self.sort = saved_sort if saved_sort in SORTS else "updated"
        self.tags, self.query = [], ""
        self.selected = None  # the prompt being read
        self.marked = set()  # ids, when several prompts are selected
        self.setAcceptDrops(True)
        self.blank_cache = {}
        self.setWindowTitle("PROMPT DB")
        self.setMinimumSize(980, 600)
        size = settings.get("window_size", [1320, 820])
        if isinstance(size, list) and len(size) == 2:
            self.resize(max(980, int(size[0])), max(600, int(size[1])))
        else:
            self.resize(1320, 820)

        self.search_timer = QTimer(self, singleShot=True, interval=140)
        self.search_timer.timeout.connect(self.reload_list)
        self.notice_timer = QTimer(self, singleShot=True, interval=4000)
        self.notice_timer.timeout.connect(self._hide_notice)
        for keys, action in (("Ctrl+N", self.new_prompt),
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
        QApplication.instance().setStyleSheet(theme.stylesheet(self.settings.dark))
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
        t = self.settings.t
        pane = QWidget()
        pane.setObjectName("sidebar")
        pane.setMinimumWidth(210)
        box = QVBoxLayout(pane)
        box.setContentsMargins(14, 18, 14, 14)
        box.setSpacing(8)

        brand = QWidget()
        brand_box = QVBoxLayout(brand)
        brand_box.setContentsMargins(8, 0, 0, 8)
        brand_box.setSpacing(1)
        brand_box.addWidget(label("PROMPT DB", "wordmark"))
        brand_box.addWidget(label(t("tagline"), "wordmarkSub"))
        box.addWidget(brand)

        self.sections = QListWidget()
        self.sections.setObjectName("sections")
        self.sections.setMouseTracking(True)
        self.sections.setItemDelegate(NavDelegate(self.sections, self.settings))
        self.sections.setAccessibleName(t("f_kind"))
        self.sections.currentItemChanged.connect(self.choose_section)
        self.sections.setFixedHeight(312)
        box.addWidget(self.sections)

        self.tags_title = label(t("tags"), "heading")
        self.tags_title.setContentsMargins(10, 10, 0, 2)
        box.addWidget(self.tags_title)
        self.tag_list = QListWidget()
        self.tag_list.setObjectName("sections")
        self.tag_list.setMouseTracking(True)
        self.tag_list.setItemDelegate(NavDelegate(self.tag_list, self.settings))
        self.tag_list.setAccessibleName(t("tags"))
        self.tag_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        self.tag_list.setToolTip(t("tags_tip"))
        self.tag_list.itemSelectionChanged.connect(self.choose_tags)
        box.addWidget(self.tag_list, 2)

        box.addWidget(divider())
        box.addWidget(button(t("connect"), lambda: ConnectDialog(self, self.settings).exec(), "sidebarBtn"))
        menu = QMenu()
        menu.addAction(t("import"), self.import_file)
        export = menu.addMenu(t("export"))
        add_formats(export, self.export_file)
        menu.addSeparator()
        menu.addAction(t("backup_now"), self.backup_now)
        menu.addAction(t("backups"), self.open_backups)
        archive = menu_button(t("more"), menu, "sidebarBtn")
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(archive, 1)
        row.addWidget(button("EN" if self.settings.language == "tr" else "TR", self.switch_language))
        look = button("☀" if self.settings.dark else "☾", self.switch_theme)
        look.setToolTip(t("light" if self.settings.dark else "dark"))
        look.setAccessibleName(look.toolTip())
        row.addWidget(look)
        box.addLayout(row)
        return pane

    def build_list(self):
        t = self.settings.t
        pane = QWidget()
        pane.setObjectName("listPane")
        pane.setMinimumWidth(320)
        box = QVBoxLayout(pane)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(0)
        top = QVBoxLayout()
        top.setContentsMargins(14, 18, 14, 12)
        top.setSpacing(10)
        self.search = QLineEdit(self.query)
        self.search.setObjectName("searchBox")
        self.search.setPlaceholderText(t("search"))
        self.search.setClearButtonEnabled(True)
        self.search.setToolTip(t("search_tip"))
        self.search.setAccessibleName(t("search"))
        self.search.textChanged.connect(self.on_search)
        first = QHBoxLayout()
        first.addWidget(self.search, 1)
        first.addWidget(button(t("new"), self.new_prompt, "primary"))
        top.addLayout(first)
        second = QHBoxLayout()
        self.count = label(name="muted")
        second.addWidget(self.count, 1)
        self.sorting = QComboBox()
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
        self.list.setItemDelegate(PromptDelegate(self.list, self.settings))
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
        empty_box.setContentsMargins(20, 24, 20, 0)
        empty_box.setSpacing(12)
        empty_box.addWidget(self.empty_list)
        empty_box.addWidget(self.clear_filters_btn, 0, Qt.AlignmentFlag.AlignLeft)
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
        t, kinds = self.settings.t, self.store.kind_counts()
        rows = [("all", None, t("all"), sum(kinds.values()), None),
                ("favorite", None, t("favorites"), len(self.store.list(favorite=True)), theme.colors(self.settings.dark)["star"])]
        rows += [("kind", k, t("kind_" + k), kinds.get(k, 0), theme.KIND_COLORS[k]) for k in KINDS]
        self.sections.blockSignals(True)
        self.sections.clear()
        for group, value, text, count, color in rows:
            item = QListWidgetItem(text)
            item.setData(FILTER_ROLE, (group, value))
            item.setData(NavDelegate.COUNT_ROLE, count)
            item.setData(NavDelegate.DOT_ROLE, color)
            self.sections.addItem(item)
            if (group, value) == tuple(self.section):
                self.sections.setCurrentItem(item)
        self.sections.blockSignals(False)

        tags = self.store.tag_counts()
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
                                  group == "favorite", self.sort)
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
        filtered = bool(self.query.strip() or self.tags or group != "all")
        self.empty_list.setText(self.settings.t("empty_search" if filtered else "empty_archive"))
        self.clear_filters_btn.setVisible(filtered)
        self.list_stack.setCurrentIndex(0 if prompts else 1)
        self.on_select()

    def selected_prompts(self):
        return [item.data(PROMPT_ROLE) for item in self.list.selectedItems()]

    def on_select(self):
        prompts = self.selected_prompts()
        self.marked = {p.id for p in prompts} if len(prompts) > 1 else set()
        if self.marked:
            if not isinstance(self.detail, BulkPane):
                self.show_detail(BulkPane(self))
            self.detail.show_count(len(prompts))
        elif prompts:
            self.selected = prompts[0].id
            # Rebuilding an unchanged prompt would lose the scroll position.
            if self.prompt != prompts[0]:
                self.show_detail(DetailPane(self, prompts[0]))
        else:
            empty = label(self.settings.t("empty_detail"), "empty")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.show_detail(empty)

    def show_detail(self, widget):
        if self.detail:
            self.detail.hide()
            self.detail.deleteLater()
        self.detail = widget
        self.detail_holder.layout().addWidget(widget)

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

    def clear_filters(self):
        self.section, self.tags, self.query = ("all", None), [], ""
        self.settings.set("section", ["all", None])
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
        if hasattr(self, "splitter"):
            self.settings.set("splitter_sizes", self.splitter.sizes())
        self.settings.set("window_maximized", self.isMaximized())
        if not self.isMaximized():
            self.settings.set("window_size", [self.width(), self.height()])
        super().closeEvent(event)

    def open_list_menu(self, pos):
        item = self.list.itemAt(pos)
        if not item:
            return
        t = self.settings.t
        menu = QMenu(self)
        if self.marked and item.isSelected():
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
        visible = self.store.list(self.query, value if group == "kind" else None, self.tags, group == "favorite")
        if all(p.id != prompt.id for p in visible):
            self.section, self.tags, self.query = ("all", None), [], ""
            self.search.blockSignals(True)
            self.search.clear()
            self.search.blockSignals(False)
        self.reload()

    def new_prompt(self):
        def save(data):
            self.show_prompt(self.store.create(data))
            self.say(self.settings.t("saved"))
        kind = self.section[1] if self.section[0] == "kind" else "chat"
        EditorDialog(self, self.settings, save, kind=kind).exec()

    def edit_prompt(self):
        prompt = self.prompt
        if not prompt:
            return

        def save(data):
            self.show_prompt(self.store.update(prompt.id, data))
            self.say(self.settings.t("saved"))
        EditorDialog(self, self.settings, save, prompt).exec()

    def duplicate_prompt(self):
        data = portability.as_dict(self.prompt)
        for key in ("created_at", "updated_at", "favorite", "use_count", "last_used_at"):
            data.pop(key, None)
        data["title"] = self.settings.t("copy_suffix", title=self.prompt.title)
        self.show_prompt(self.store.create(data))

    def delete_prompt(self):
        prompts, t = self.selected_prompts(), self.settings.t
        if not prompts:
            return
        several = len(prompts) > 1
        question = t("bulk_delete_ask", n=len(prompts)) if several else t("delete_ask", title=prompts[0].title)
        if not ask(self, question, t("delete"), t("cancel")):
            return
        if several:
            self.store.backup(paths.backup_dir())  # if this fails, nothing is deleted
        gone = {p.id for p in prompts}
        # Continue with the nearest prompt that is left, not at the top of the list.
        shown = [self.list.item(i).data(PROMPT_ROLE).id for i in range(self.list.count())]
        last = max(i for i, each in enumerate(shown) if each in gone)
        left = [i for i in shown[last + 1:] + shown[:last][::-1] if i not in gone]
        self.store.delete(*gone)
        self.selected, self.marked = (left[0] if left else None), set()
        self.reload()
        self.say(t("bulk_deleted", n=len(prompts)) if several else t("deleted"))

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
        self.reload_list()
        self.say(self.settings.t("copied_missing", names=", ".join(missing)) if missing else self.settings.t("copied"))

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

    def open_backups(self):
        paths.backup_dir().mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(paths.backup_dir())))


