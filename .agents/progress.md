# Progress — PROMPT DB

## Completed Features

### Core & Data Storage
- [x] `promptdb/paths.py`: Data directory resolution (`%APPDATA%/PromptDB`, `PROMPTDB_HOME` override), DB, backup, and settings paths.
- [x] `promptdb/store.py`: Embedded SQLite `Store(path, readonly=False)` with `KINDS`, `NEGATIVE_KINDS`, `SORTS` (`updated`, `created`, `used`, `title`), `model`, `notes`, `use_count`, `last_used_at`, automatic `_ensure_columns()` schema upgrade, `mark_used()`, version history (`versions`, `restore`), daily/rotating backups, and Turkish/accent-insensitive search (`fold()`).
- [x] `promptdb/templating.py`: `variables(text)`, `render(text, values)`, shared regex `PATTERN`.
- [x] `promptdb/portability.py`: `parse_import`, `import_prompts`, `export` (includes `model`, `notes`, `use_count`, `last_used_at`), and one-time read-only `migrate_legacy` from `prompts_data.json`.
- [x] `promptdb/settings.py`: Atomic `.tmp` + `replace()` persistence for theme, language, sort, active section, splitter sizes, window size, and maximized state.

### Read-Only AI Access (MCP)
- [x] `promptdb/mcp_server.py`: Standard-library stdio MCP server (`mode=ro`) with `search_prompts` (includes `model`), `get_prompt` (includes `model`, `notes`), and `list_categories`.
- [x] `promptdb/connect.py`: Generates Claude Code CLI command and JSON MCP configuration (`PROMPTDB_HOME`-aware, avoids `pythonw.exe`).
- [x] `prompt_db_mcp.py`: Entry point for AI tools.

### Modern Desktop UI
- [x] `promptdb/ui/theme.py`: Modern light (`#FFFFFF`/`#F8F9FB`/`#F3F4F6`, `#4F46E5` indigo) and deep obsidian dark (`#161B27`/`#121620`/`#0D1017`, `#6366F1` indigo) palettes, rounded corners, thin scrollbars, button variants (`primary`, `ghost`, `danger`, `sidebarBtn`), pills, `#card`, `#noticeBar`.
- [x] `promptdb/ui/widgets.py`: Antialiased floating rounded `PromptDelegate` cards (accent bar, rounded thumbnail mask, kind/model/`#tag` pills, gold star, `N×` badge), `NavDelegate` (circular dots, right-aligned pill counts, `HEIGHT = 29`), `SlotHighlighter`, `PromptText`, `divider()`, fixed `local_date()` (`QDateTime`).
- [x] `promptdb/ui/dialogs.py`: `EditorDialog` with `model` & `notes` fields and spaced image row; `HistoryDialog`; `ConnectDialog`.
- [x] `promptdb/ui/main_window.py`: Three-pane `MainWindow` with `Local AI Archive` header, fixed-height `sections` list (`312px`), `#card` variable section, `Copy all`, per-prompt blank cache, right-click list menu, `Clear filters`, `Back up now`, `Ctrl+K` / `Ctrl+Shift+N`, persisted geometry & splitter sizes.
- [x] `main.py`: Launches app with daily backup, one-time legacy migration, and restores `window_maximized`.
- [x] `translations.json`: Full EN/TR parity including all new keys.

### Second round (2026-12-28, after `6006466`)
- [x] `{{name=default}}` (`templating.defaults/resolve`), also in MCP (`defaults_used`).
- [x] Multi-tag filter (AND) in the UI and in MCP `search_prompts` (`tags`).
- [x] Multi-select with `BulkPane`: tags, kind, favorite, export, delete (backup first). `Store.update_many` is all-or-nothing.
- [x] History dialog shows all fields and a word diff against the current version (`promptdb/compare.py`).
- [x] Import preview; drag and drop of `.json`/`.db` onto the window and images onto the editor.
- [x] Fixed: XML export crashed on `use_count`; broken Turkish letters in `connect_generic*`; `ETIKETLER` casing; missing combo/menu arrows and checkbox frame; harsh dividers; low-contrast indigo text in dark theme (`accent_text`).

### Cleanup, Docs & Verification
- [x] Installed `PyQt6==6.12.2`, `PyQt6-Qt6==6.12.1`, `PyQt6-sip==13.13.2` in Python 3.15.
- [x] Removed legacy root modules (`layouts.py`, `utilities.py`, `widgets.py`).
- [x] Updated `README.md`, created `requirements.txt` and `.gitignore`.
- [x] Verified syntax (`python -m compileall -q main.py prompt_db_mcp.py promptdb`).
- [x] Verified real Windows-rendered UI screenshots across light/dark × TR/EN + dialogs.
- [x] Checked off completed tasks in `docs/superpowers/plans/2026-12-28-prompt-db-v1.md`.
- [x] Synced `.agents/` memory bank (single `AGENTS.md` and `tests/` removed per user direction).

## Notable Git Milestones

- `5065499` — Initial commit
- `ca36a86` — alpha 0.1
- `710f66f` — Update README.md
- `f036511` — VERSION 0.0.1
- `df8c101` — VERSION 0.0.2
- `9fd5f61` — X
- `6006466` UI UPDATE — PROMPT DB v1 overhaul, extended data model, modern UI redesign, legacy cleanup, README/requirements/.gitignore

## Optional Future Improvements

- [ ] End-to-end test with a real local AI tool (Claude Code / Claude Desktop / Cursor).
- [ ] Optional SQLite `WAL` mode and `FTS5` full-text search index for very large archives (10k+ prompts).
- [ ] Folders/collections.
- [ ] Copy cover images into the data folder (today only the path is stored, so moving the file loses the cover).
