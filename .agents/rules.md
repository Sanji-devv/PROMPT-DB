# Rules & Conventions — PROMPT DB

## Architecture & Dependency Rules

1. **Single external dependency:** Only `PyQt6` may be added as a third-party package. Core modules and the MCP server must stay standard-library only.
2. **Keep UI and core separate:** `promptdb/` (outside `promptdb/ui/`) must never import PyQt6 so the MCP server and tests can run headless without GUI overhead.
3. **Do not touch EXE artifacts:** Never generate an EXE or modify `build/`, `dist/`, or `main.spec`.

## Data Safety & Security Rules

1. **Legacy file is read-only:** Never write to or alter `prompts_data.json`.
2. **User data stays outside the repo:** All runtime data (`prompts.db`, `backups/`, `settings.json`) must go through `promptdb/paths.py` (`%APPDATA%/PromptDB`, overridable via `PROMPTDB_HOME`).
3. **AI access is strictly read-only:** `mcp_server.py` must always open SQLite with `Store(..., readonly=True)` (`mode=ro`) and never expose write/delete tools.
4. **Atomic/safe imports:** A malformed import file must raise an error without writing anything to the database.
5. **Plain-text UI rendering:** Always display user-supplied text via `Qt.TextFormat.PlainText` (e.g., `promptdb/ui/widgets.py:label()`), never as HTML.
6. **Preserve hidden negative prompt text:** Switching a prompt away from `image`/`video` hides the negative prompt field but must not clear its stored value.

## Localization & UX Rules

1. **Full EN/TR parity:** Every UI text key added to `translations.json` must exist in both `en` and `tr`.
2. **Turkish-aware search:** Use `fold()` from `promptdb/store.py` so `İ/ı/I` and accented characters match consistently (`ışık` == `IŞIK`).
3. **Literal template filling:** `render()` in `promptdb/templating.py` must insert values literally so `\1` and `{{x}}` are never treated as regex escapes or re-expanded.
4. **Preserve distinct duplicates:** Prompts with the same title but different content must both be kept during import/migration.

## Verification Rules

- Run syntax check after code changes:
  `python -m compileall -q main.py prompt_db_mcp.py promptdb`
- Keep MCP error handling resilient when `prompts.db` does not exist yet (server stays running, returns readable error).
- Use `PROMPTDB_HOME` pointing to a temp directory for manual UI testing and screenshots so real user data is never touched.

## Working With the User

- **Never commit or push.** The user does that. Leave changes in the working tree and suggest a commit message.
- **No AI attribution.** No `Co-Authored-By` or "Generated with" lines in commit messages or pull requests, including suggested ones.
- Short codes such as `K1` or `B2` are defined in `commands.md`.

## Memory Rules

- `.agents/` is tracked in git and the repo is on GitHub: no secrets, personal paths, e-mail addresses or prompt contents in it.
- At the end of a work session update `activeContext.md` and `progress.md`; add an entry to `decisions.md` when a decision is made.
- Write files as UTF-8 and check Turkish letters afterwards (they were once saved as `?`).
