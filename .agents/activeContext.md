# Active Context — PROMPT DB

## Current Status

- **State:** The second round of features is done on top of `6006466`; the user commits it (see `progress.md`, "Second round"). No work is half finished.
- **Recent Work:**
  - **Extended Data Storage (Embedded SQLite):** Added `model`, `notes`, `use_count`, and `last_used_at` columns with automatic safe migration (`_ensure_columns()`), `mark_used()`, and `sort="used"` (Most used). `settings.json` now uses atomic `.tmp` + `replace()` writes and persists `sort`, `section`, `splitter_sizes`, `window_size`, and `window_maximized`.
  - **Modern UI Redesign (Linear/Raycast-inspired):**
    - Completely replaced the old flat teal-grey boxed theme in `promptdb/ui/theme.py` with a crisp white light theme and deep obsidian dark theme (`#0D1017`/`#121620`/`#161B27`) with indigo accent (`#4F46E5`/`#6366F1`).
    - Upgraded `promptdb/ui/widgets.py` with floating rounded `PromptDelegate` cards (rounded vertical kind bar, rounded thumbnail mask, kind/model/`#tag` pills, warm gold star, `N×` usage badge), `NavDelegate` with circular dots and right-aligned pill counts, and `divider()`.
    - Upgraded `promptdb/ui/dialogs.py` (`EditorDialog`) with optional `model` and `notes` fields and improved image row spacing.
    - Upgraded `promptdb/ui/main_window.py` with `Local AI Archive` brand header, non-clipping kinds sidebar (`312px`), `#card` wrapper for `{{variable}}` inputs, `Copy all` button, per-prompt variable value cache, right-click list context menu, `Clear filters` button, `Back up now` menu action, `Ctrl+K` / `Ctrl+Shift+N` shortcuts, and persisted window/splitter state.
    - Fixed `local_date()` (`QDateTime` so `HH:mm` renders real time) and `Qt.AlignmentFlag.AlignRight` in `PromptDelegate`.
  - **Cleanup & Docs:** Removed legacy root modules (`layouts.py`, `utilities.py`, `widgets.py`). Updated `README.md`, created `requirements.txt` and `.gitignore`, checked off all tasks in `docs/superpowers/plans/2026-12-28-prompt-db-v1.md`.
  - **MCP & Portability:** Updated `portability.py` (`EXPORT_FIELDS`) and `mcp_server.py` to expose `model` and `notes` (read-only).
  - **Verification:** `python -m compileall -q main.py prompt_db_mcp.py promptdb` passes cleanly; real Windows-rendered screenshots verified across light/dark × TR/EN + dialogs.
- **Note on Tests:** `tests/` was intentionally removed per user request to focus directly on UI and data-storage usefulness without maintaining a test suite.

## Potential Next Steps

- The user will choose the next improvements; short codes for them are in `commands.md`.
- The MCP server was checked over real stdio with a scripted client; still to do: a real local AI client (Claude Code, Claude Desktop, or Cursor).
- Optional storage optimizations if the archive grows very large (10k+ prompts): SQLite `WAL` mode and/or `FTS5` full-text index.
- Optional UI polish: live search highlight in list cards, or keyboard navigation shortcuts inside dialogs.
