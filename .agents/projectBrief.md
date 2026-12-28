# Project Brief — PROMPT DB

## Purpose

**PROMPT DB** is a local desktop application for storing, organizing, and reusing prompts of any kind (`image`, `video`, `audio`, `chat`, `system`, `code`, `writing`, `other`), designed so local AI tools (Claude Code, Claude Desktop, Cursor) can search and read the archive directly without manual copy-pasting.

## Core Goals

- **Universal prompt archive:** Store any prompt type with title, kind, body, optional negative prompt (for `image`/`video`), description, tags, favorite flag, and optional image path.
- **Fast, forgiving search & organization:** Filter by kind, tag, and favorite; search across title, body, description, and tags with Turkish (`İ/ı/I`) and accent-insensitive matching; sort by updated, created, or title.
- **Safe templating:** Detect and highlight `{{variable}}` placeholders and fill them before copying.
- **Data safety:** Delete confirmation, per-prompt version history with restore, daily automatic backups, and lossless one-time migration from legacy `prompts_data.json`.
- **Direct read-only AI access:** Local stdio MCP server lets AI tools search, list categories, and fetch prompts (with variable substitution) even when the GUI app is closed.
- **Bilingual, themed desktop UI:** Three-pane PyQt6 interface with light/dark themes and English/Turkish translations.

## Target Users

- **Desktop Users:** Manage personal prompt libraries, organize with tags/favorites, fill template variables, and copy prompts with one click (including for browser-based AI tools like ChatGPT/Gemini).
- **Local AI Tool Users (Claude Code, Claude Desktop, Cursor):** Connect via the ready-made command/JSON in the "Connect to AI" dialog so assistants can query the prompt archive directly.

## Scope (v1 Features)

1. Three-pane UI (kinds sidebar / prompt list / detail pane), dark & light themes, EN & TR.
2. Prompt kinds: `image`, `video`, `audio`, `chat`, `system`, `code`, `writing`, `other`.
3. Tags, favorites, description, multi-field Turkish-insensitive search, sorting.
4. `{{variable}}` highlighting and fill-to-copy workflow.
5. Negative prompt field shown only for `image` and `video` (hidden text preserved on kind switch).
6. Version history, one-click restore, delete confirmation, automatic daily backups.
7. Import/export portability and lossless one-time migration from `prompts_data.json`.
8. Read-only stdio MCP server (`search_prompts`, `get_prompt`, `list_categories`).
9. "Connect to AI" dialog generating ready-to-use Claude Code CLI command and JSON config.

## Out of Scope (v1)

- Building/updating EXE bundles (`build/`, `dist/`, `main.spec` stay untouched).
- Cloud hosting or exposing the archive to the internet.
- User accounts or authentication.
- Calling AI models directly from inside the desktop app.
