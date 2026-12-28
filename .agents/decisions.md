# Decisions (ADR) — PROMPT DB

The following decisions are derived from `docs/superpowers/specs/2026-12-28-prompt-db-v1-design.md`, `docs/superpowers/plans/2026-12-28-prompt-db-v1.md`, and the current codebase.

## D-01: Local SQLite Storage + Read-Only stdio MCP Server

- **Decision:** Keep all prompts in a local SQLite database (`prompts.db`) and expose them to AI tools (Claude Code, Claude Desktop, Cursor) via a separate stdio MCP server process (`prompt_db_mcp.py`).
- **Rationale:** Data stays private on the user's machine, AI tools can search and read the archive even when the desktop app is closed, and there is no hosting/cloud complexity. Browser-based chat tools can use one-click copy instead.

## D-02: Zero Extra Dependencies Beyond `PyQt6`

- **Decision:** Keep `PyQt6` as the sole third-party dependency. Implement the MCP stdio server and all core features using the Python standard library (`sqlite3`, `json`, `unicodedata`, `sys`, etc.).
- **Rationale:** Minimizes installation friction and keeps the codebase lightweight, auditable, and easy to maintain.

## D-03: Strict Read-Only AI Access (`mode=ro`)

- **Decision:** The MCP server opens SQLite with `Store(path, readonly=True)` (`mode=ro`) and annotates all tools with `readOnlyHint: True, openWorldHint: False`.
- **Rationale:** AI tools must never be able to modify or delete saved prompts.

## D-04: Store User Data Outside the Repository (`%APPDATA%/PromptDB`)

- **Decision:** Place `prompts.db`, `backups/`, and `settings.json` under `%APPDATA%/PromptDB` (or `$XDG_DATA_HOME/PromptDB`), overridable via `PROMPTDB_HOME`.
- **Rationale:** Prevents personal prompt archives, backups, and settings from ending up in Git or OneDrive sync, and allows isolated testing/verification with `PROMPTDB_HOME`.

## D-05: Lossless One-Time Legacy Migration (Read-Only `prompts_data.json`)

- **Decision:** Never write to or modify the legacy `prompts_data.json`. Migrate it once into SQLite on app startup via `portability.migrate_legacy()`, preserving existing entries and categorizing `"SUNO MOONLIT REVERIE"` as `audio`.
- **Rationale:** Guarantees zero data loss and safe rollback if needed.

## D-06: Three-Pane Desktop UI With Kind Spine Colours & Slot Highlighting

- **Decision:** Replace the old flow-grid card UI (and the earlier flat teal-grey v1 theme) with a Linear/Raycast-inspired three-pane layout: crisp white light theme and deep obsidian dark theme (`#0D1017`/`#121620`/`#161B27`) with indigo accent (`#4F46E5`/`#6366F1`), floating rounded prompt cards (`PromptDelegate`), circular dots with right-aligned pill counts (`NavDelegate`), `#card` variable container, and `SlotHighlighter` for `{{variable}}` tokens.
- **Rationale:** The earlier flat teal-grey slab aesthetic looked dated and cramped; floating rounded cards, refined pill chips, and clear typography hierarchy make the archive fast and pleasant to scan.

## D-07: Negative Prompt Visibility Without Data Loss

- **Decision:** Show the negative prompt field only for `image` and `video` kinds, but never clear or discard existing negative text when switching to another kind.
- **Rationale:** Keeps the editor clean for chat/code/writing prompts while preventing accidental text loss during kind changes.

## D-08: Do Not Rebuild EXE (`build/`, `dist/`, `main.spec`)

- **Decision:** Leave legacy PyInstaller artifacts (`build/`, `dist/`, `main.spec`) untouched and do not generate a new EXE in v1.
- **Rationale:** Explicitly out of scope per user direction; focus stays on UI, core features, and AI integration.

## D-09: Safe Plain-Text Rendering & Literal Template Substitution

- **Decision:** Render all user-supplied text with `Qt.TextFormat.PlainText` (never HTML). Substitute `{{variable}}` values literally so sequences like `\1` or nested `{{x}}` are inserted verbatim.
- **Rationale:** Prevents HTML/UI injection issues and avoids regex backreference bugs during rendering.

## D-10: Resilient MCP Behavior When Database Is Missing

- **Decision:** When `prompts.db` does not exist yet, MCP tool calls return a clear user-facing message (telling the user to open PROMPT DB) while keeping the server process alive.
- **Rationale:** A user may connect the MCP server before launching the desktop app for the first time.

## D-11: Keep Embedded SQLite Over Pure JSON (With Full JSON Export/Import)

- **Decision:** Retain embedded single-file SQLite (`prompts.db`) rather than switching back to a single flat JSON file; keep human-readable JSON available via **Archive → Export → JSON** and **Import**.
- **Rationale:** SQLite requires no external server, updates single rows atomically (important for `use_count`, favorites, and history), and supports concurrent read-only AI access (`mode=ro`) safely.

## D-12: Focus on Direct Feature & UI Iteration (No Test Suite)

- **Decision:** Per user direction, `tests/` was removed; verification relies on `compileall` and real Windows-rendered screenshot inspection using a temporary `PROMPTDB_HOME` archive.
- **Rationale:** Prioritizes fast UI and usability iteration with minimal overhead.

## D-13: Track `.agents/` in Git

- **Decision:** `.agents/` is no longer ignored.
- **Rationale:** The notes must survive a new computer or a fresh clone. They therefore must not contain personal data (see `rules.md`).
