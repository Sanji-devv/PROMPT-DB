"""Ready-made settings that connect AI tools to the archive."""
import json
import os
import sys
from pathlib import Path

from . import paths


def _python():
    exe = Path(sys.executable)
    # pythonw has no stdin/stdout, and the server talks over those.
    if exe.name.lower() == "pythonw.exe":
        exe = exe.with_name("python.exe")
    return str(exe)


def claude_code_command() -> str:
    env = f'--env "PROMPTDB_HOME={paths.data_dir()}" ' if os.environ.get("PROMPTDB_HOME") else ""
    return f'claude mcp add prompt-db --scope user {env}-- "{_python()}" "{paths.MCP_ENTRY}"'


def json_config() -> str:
    server = {"command": _python(), "args": [str(paths.MCP_ENTRY)]}
    if os.environ.get("PROMPTDB_HOME"):
        server["env"] = {"PROMPTDB_HOME": str(paths.data_dir())}
    return json.dumps({"mcpServers": {"prompt-db": server}}, indent=2, ensure_ascii=False)
