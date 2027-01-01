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


def _server() -> list:
    """Program and arguments that start the server."""
    if getattr(sys, "frozen", False):  # the built .exe has no separate Python
        return [sys.executable, "--mcp"]
    return [_python(), str(paths.MCP_ENTRY)]


def claude_code_command() -> str:
    env = f'--env "PROMPTDB_HOME={paths.data_dir()}" ' if os.environ.get("PROMPTDB_HOME") else ""
    program, argument = _server()
    return f'claude mcp add prompt-db --scope user {env}-- "{program}" "{argument}"'


def json_config() -> str:
    program, argument = _server()
    server = {"command": program, "args": [argument]}
    if os.environ.get("PROMPTDB_HOME"):
        server["env"] = {"PROMPTDB_HOME": str(paths.data_dir())}
    return json.dumps({"mcpServers": {"prompt-db": server}}, indent=2, ensure_ascii=False)
