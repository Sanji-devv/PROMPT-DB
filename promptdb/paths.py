"""Where the app keeps its files."""
import os
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
LEGACY_DATA = PROJECT_DIR / "prompts_data.json"
LEGACY_SETTINGS = PROJECT_DIR / "settings.json"
TRANSLATIONS = PROJECT_DIR / "translations.json"
MCP_ENTRY = PROJECT_DIR / "prompt_db_mcp.py"


def data_dir() -> Path:
    """User data lives outside the project so it never ends up in git."""
    override = os.environ.get("PROMPTDB_HOME")
    if override:
        return Path(override).resolve()
    base = os.environ.get("APPDATA") or os.environ.get("XDG_DATA_HOME")
    return (Path(base) if base else Path.home() / ".local" / "share") / "PromptDB"


def database_path() -> Path:
    return data_dir() / "prompts.db"


def backup_dir() -> Path:
    return data_dir() / "backups"


def image_dir() -> Path:
    return data_dir() / "images"


def settings_path() -> Path:
    return data_dir() / "settings.json"
