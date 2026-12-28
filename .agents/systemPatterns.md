# System Patterns — PROMPT DB

## 1. Layered Architecture (Headless Core + UI + MCP)

- **`promptdb/` (Core):** Pure Python + `sqlite3`. Shared by both the desktop app and the MCP server.
- **`promptdb/ui/` (Desktop UI):** PyQt6 layer consuming `Store`, `Settings`, `portability`, `templating`, and `connect`.
- **`prompt_db_mcp.py` (AI Server):** Separate stdio process communicating over stdin/stdout with AI tools, opening the same `prompts.db` in read-only mode.

## 2. SQLite Storage & Versioning (`promptdb/store.py`)

- Tables:
  - `prompts`: `id`, `title`, `kind`, `body`, `negative`, `description`, `tags` (JSON array), `image_path`, `model`, `notes`, `favorite`, `use_count`, `last_used_at`, `created_at`, `updated_at`.
  - `versions`: `id`, `prompt_id` (FK `ON DELETE CASCADE`), `content` (JSON snapshot of `CONTENT_FIELDS`), `saved_at`.
  - `meta`: key/value store (tracks one-time migration state, etc.).
- `_ensure_columns()` upgrades older `prompts.db` files automatically via `ALTER TABLE` without losing data.
- `favorite`, `use_count`, and `last_used_at` are intentionally excluded from `CONTENT_FIELDS` so toggling a favorite or copying does not clutter version history.
- `Store(path, readonly=False)` supports read-only URI mode (`mode=ro`) for safe concurrent AI reads.
- `update_many({id: data})` applies all changes or none; bulk actions use it.
- `backup_daily(folder)` and `backup(folder, keep)` maintain rotating SQLite backups automatically.

## 3. Turkish & Accent-Insensitive Search (`fold()`)

- `store.py:fold()` normalizes Turkish dotted/dotless I (`İ`, `I`, `ı`) and strips diacritics via `unicodedata`.
- `store.list()` searches across `title`, `body`, `negative`, `description`, `notes`, `model`, and `tags`, requiring all query words to match, and ranks title matches first.

## 4. Safe Templating (`promptdb/templating.py`)

- Shared regex `PATTERN` detects `{{placeholder}}` tokens in both templating and UI highlighting (`SlotHighlighter`).
- `{{name=default}}`: `defaults(*texts)` collects defaults (first one wins, covers every use of the name); `resolve(values, *texts)` merges them with non-empty values.
- `render(text, values)` replaces placeholders literally (no regex backreference interpretation, no recursive expansion).

## 5. Portability & One-Time Migration (`promptdb/portability.py`)

- `parse_import(text)` validates the entire payload before `import_prompts(store, items)` writes anything, preventing partial corruption.
- Duplicate-title entries with different bodies are both preserved.
- `migrate_legacy(store, file)` reads `prompts_data.json` without modifying it and records completion in `meta` so migration runs only once.

## 6. Read-Only MCP Protocol Server (`promptdb/mcp_server.py`)

- Pure standard library JSON-RPC over stdio supporting protocol versions `2025-11-25`, `2025-06-18`, `2025-03-26`, and `2024-11-05`.
- Tools (all marked `readOnlyHint: True, openWorldHint: False`):
  - `search_prompts(query, kind, tag, tags, favorite, limit, offset)`; several tags means AND
  - `get_prompt(id | title, variables)`; reports `missing_variables` and `defaults_used`
  - `list_categories()`
- Validates inputs via `_integer`, `_string`, and raises `ToolError` for readable model-facing messages.
- Handles a missing `prompts.db` gracefully without exiting.

## 7. `connect.py` Helper

- Uses `sys.executable` but swaps `pythonw.exe` → `python.exe` because `pythonw` has no stdin/stdout for stdio MCP.
- Includes `PROMPTDB_HOME` in the generated Claude Code command and JSON config whenever set in the environment.

## 8. Three-Pane PyQt6 UI (`promptdb/ui/`)

- **Sidebar:** `PROMPT DB` / `tagline` header, `NavDelegate` kind & tag rows with circular dots and right-aligned pill counts, fixed-height kinds list (`312px`) so all 10 rows stay visible, `Connect an AI`, `Archive` menu (Import, Export, Back up now, Open backups folder), language & theme toggles.
- **List pane:** Rounded `#searchBox`, sort selector (including `Most used`), `New prompt` button, floating rounded `PromptDelegate` cards (accent bar, rounded thumbnail mask, kind/model/`#tag` pills, gold star, `N×` badge), right-click context menu, `Clear filters` button in empty search state, `#noticeBar` toast strip.
- **Detail pane:** Title & gold star, kind/model/`#tag` pills, primary/secondary/ghost action bar (`Copy prompt`, `Copy negative`, `Copy all`, `Edit`), `#card` container for `{{variable}}` inputs with per-prompt session cache, rounded prompt/negative/notes blocks, clean dividers, footer actions (`History`, `Duplicate`, soft-red `Delete`), usage stats strip.
- **Bulk pane:** Replaces the detail pane when several prompts are selected. `MainWindow.marked` holds their ids, `selected` the prompt being read.
- **Text colour:** Use `accent_text`, not `accent`, for indigo text (contrast in the dark theme).
- **Dialogs:** `EditorDialog` (dynamic negative field visibility without losing text, optional `model` & `notes` fields, spaced image row), `HistoryDialog` (all fields, word diff from `compare.py`), `ConnectDialog`.
- **Theme:** Light (`#FFFFFF`/`#F8F9FB`/`#F3F4F6`, indigo `#4F46E5`) and Dark (`#161B27`/`#121620`/`#0D1017`, indigo `#6366F1`).
