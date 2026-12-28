# Tech Context — PROMPT DB

## Tech Stack

- **Language:** Python 3.15
- **UI Framework:** `PyQt6==6.12.2` (`PyQt6-Qt6==6.12.1`, `PyQt6-sip==13.13.2`) — only third-party dependency.
- **Database:** `sqlite3` (Python standard library).
- **MCP Server:** Custom stdio JSON-RPC implementation using Python standard library.
- **Testing:** No test suite in the repo (see D-12). Check changes with a throwaway script and a temporary `PROMPTDB_HOME`.

## Key Commands (run from the repo root)

```powershell
# Run desktop application
python main.py

# Check Python syntax across all modules
python -m compileall -q main.py prompt_db_mcp.py promptdb

# Start MCP server manually (normally invoked over stdio by an AI client)
python prompt_db_mcp.py
```

## Runtime Data Locations (`promptdb/paths.py`)

| Path | Role |
|---|---|
| `%APPDATA%/PromptDB` (or `$PROMPTDB_HOME`) | Default user data directory outside the repo |
| `<data_dir>/prompts.db` | Main SQLite database (`prompts`, `versions`, `meta`) |
| `<data_dir>/backups/` | Automatic daily and rotating SQLite backups |
| `<data_dir>/settings.json` | User theme (`is_dark_theme`) and language (`language`) |
| `<repo>/prompts_data.json` | Legacy data file (read-only migration source) |
| `<repo>/settings.json` | Legacy settings fallback |
| `<repo>/translations.json` | UI strings (`en` and `tr`) |

## Project Directory Structure

```text
PROMPT-DB/
├── main.py                      # PyQt6 desktop app entry point
├── prompt_db_mcp.py             # Read-only stdio MCP server entry point
├── translations.json            # EN / TR UI text catalog
├── prompts_data.json            # Legacy archive (read-only)
├── settings.json                # Legacy settings fallback
├── README.md                    # Updated for v1
├── requirements.txt             # PyQt6>=6.10
├── .gitignore                   # Ignores cache, IDE, DB, backups, secrets (.agents/ is tracked)
├── .agents/                     # Structured project memory bank
│   ├── activeContext.md
│   ├── commands.md
│   ├── decisions.md
│   ├── progress.md
│   ├── projectBrief.md
│   ├── rules.md
│   ├── systemPatterns.md
│   └── techContext.md
├── promptdb/
│   ├── __init__.py
│   ├── paths.py                 # Data/DB/backup/settings paths (PROMPTDB_HOME)
│   ├── store.py                 # SQLite Store, versions, backups, usage stats, Turkish search
│   ├── templating.py            # {{variable}} / {{variable=default}} discovery & literal render
│   ├── compare.py               # Word diff between two versions
│   ├── portability.py           # Import/export & one-time legacy migration
│   ├── settings.py              # Atomic settings persistence & translations loader
│   ├── connect.py               # Claude Code command & JSON MCP config generator
│   ├── mcp_server.py            # Read-only stdio MCP server
│   └── ui/
│       ├── __init__.py
│       ├── theme.py             # Modern light/dark palettes, KIND_COLORS, QSS
│       ├── widgets.py           # NavDelegate, PromptDelegate, SlotHighlighter, PromptText, menu_button, divider
│       ├── assets/              # Chevron and check icons used by the stylesheet
│       ├── dialogs.py           # Editor (with model/notes), History, and Connect dialogs
│       └── main_window.py       # Three-pane MainWindow, DetailPane, BulkPane
├── docs/superpowers/
│   ├── specs/2026-12-28-prompt-db-v1-design.md
│   └── plans/2026-12-28-prompt-db-v1.md
├── build/                       # Legacy PyInstaller output (do not touch)
├── dist/                        # Legacy EXE output (do not touch)
└── main.spec                    # Legacy PyInstaller spec (do not touch)
```

## Prompt Kinds (`promptdb/store.py`)

`KINDS = ("image", "video", "audio", "chat", "system", "code", "writing", "other")`
`NEGATIVE_KINDS = ("image", "video")`
`SORTS = ("updated", "created", "used", "title")`

## MCP Protocol Details (`promptdb/mcp_server.py`)

- Supported protocol versions: `2025-11-25`, `2025-06-18`, `2025-03-26`, `2024-11-05`
- Tools: `search_prompts`, `get_prompt`, `list_categories`
- Annotations: `{"readOnlyHint": True, "openWorldHint": False}`
- SQLite access: `Store(paths.database_path(), readonly=True)` (`mode=ro`)
