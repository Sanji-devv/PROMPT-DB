"""Read-only MCP server (stdio): lets AI tools search and read the archive."""
import json
import sqlite3
import sys

from . import paths
from .store import KINDS, Store, fold
from .templating import defaults, render, resolve, variables

PROTOCOLS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
INSTRUCTIONS = (
    "The user's personal prompt archive, read-only. When the user refers to one of their saved prompts, "
    "find it with search_prompts, then load the full text with get_prompt. If the result lists "
    "missing_variables, ask the user for the values or take them from the conversation. defaults_used "
    "shows blanks that were filled with the prompt's own default; pass variables to change them."
)
TOOLS = [
    {
        "name": "search_prompts",
        "description": "Search the user's saved prompts by words in the title, text, description, notes, model or tags. "
                       "Leave query empty to list everything. Returns summaries; use get_prompt for the full text.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Words that must all appear."},
                "kind": {"type": "string", "enum": list(KINDS)},
                "tag": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"},
                         "description": "Only prompts that have all of these tags."},
                "collection": {"type": "string", "description": "Only prompts in this collection (project or topic)."},
                "favorite": {"type": "boolean", "description": "Only favorites."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
        },
    },
    {
        "name": "get_prompt",
        "description": "Get one saved prompt in full, by id or exact title. "
                       "Pass variables to fill its {{placeholders}}.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "integer"},
                "title": {"type": "string"},
                "variables": {"type": "object", "additionalProperties": {"type": "string"}},
            },
        },
    },
    {
        "name": "list_categories",
        "description": "List the kinds, tags and collections in the archive with how many prompts each has.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]
for _tool in TOOLS:
    _tool["annotations"] = {"readOnlyHint": True, "openWorldHint": False}


class ToolError(Exception):
    """A problem the AI can read and act on."""


def _integer(args, name, default, low, high):
    value = args.get(name, default)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ToolError(f"{name} must be an integer")
    return max(low, min(high, value))


def _string(args, name):
    value = args.get(name) or ""
    if not isinstance(value, str):
        raise ToolError(f"{name} must be a string")
    return value


def search_prompts(store, args):
    kind = _string(args, "kind")
    if kind and kind not in KINDS:
        raise ToolError(f"Unknown kind. Use one of: {', '.join(KINDS)}")
    tags = args.get("tags") or []
    if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
        raise ToolError("tags must be a list of strings")
    if _string(args, "tag"):
        tags = [*tags, args["tag"]]
    found = store.list(_string(args, "query"), kind or None, tags,
                       args.get("favorite") is True,
                       collection=_string(args, "collection") or None)
    limit, offset = _integer(args, "limit", 20, 1, 100), _integer(args, "offset", 0, 0, 10**9)
    return {
        "total": len(found),
        "prompts": [{
            "id": p.id, "title": p.title, "kind": p.kind, "model": p.model,
            "collection": p.collection, "tags": p.tags,
            "favorite": p.favorite, "description": p.description,
            "preview": " ".join(p.body.split())[:200], "variables": variables(p.body, p.negative),
        } for p in found[offset:offset + limit]],
    }


def get_prompt(store, args):
    title = _string(args, "title")
    if args.get("id") is not None:
        prompt = store.get(_integer(args, "id", None, 0, 2**63 - 1))
    elif title:
        matches = [p for p in store.list() if fold(p.title) == fold(title.strip())]
        if len(matches) > 1:
            raise ToolError("Several prompts have this title. Call again with one of these ids: "
                            + ", ".join(str(p.id) for p in matches))
        prompt = matches[0] if matches else None
    else:
        raise ToolError("Pass an id or a title")
    if prompt is None or prompt.deleted_at:
        raise ToolError("No such prompt. Use search_prompts to find it.")
    values = args.get("variables") or {}
    if not isinstance(values, dict):
        raise ToolError("variables must be an object")
    texts = prompt.body, prompt.negative
    filled = resolve(values, *texts)
    result = {
        "id": prompt.id, "title": prompt.title, "kind": prompt.kind, "tags": prompt.tags,
        "description": prompt.description, "prompt": render(prompt.body, filled),
        "missing_variables": [v for v in variables(*texts) if v not in filled],
        "updated_at": prompt.updated_at,
    }
    used = {k: v for k, v in defaults(*texts).items() if values.get(k) in (None, "")}
    if used:
        result["defaults_used"] = used
    if prompt.model:
        result["model"] = prompt.model
    if prompt.collection:
        result["collection"] = prompt.collection
    if prompt.notes:
        result["notes"] = prompt.notes
    if prompt.negative:
        result["negative_prompt"] = render(prompt.negative, filled)
    if prompt.image_path:
        result["image_path"] = prompt.image_path
    return result


def list_categories(store, args):
    return {"kinds": store.kind_counts(), "tags": store.tag_counts(),
            "collections": store.collection_counts()}


HANDLERS = {"search_prompts": search_prompts, "get_prompt": get_prompt, "list_categories": list_categories}


def call_tool(name, args):
    try:
        # Opened per call, so the app can be installed, opened or updated meanwhile.
        if not paths.database_path().exists():
            raise ToolError("The archive does not exist yet. Ask the user to open PROMPT DB once.")
        with Store(paths.database_path(), readonly=True) as store:
            text, failed = json.dumps(HANDLERS[name](store, args), ensure_ascii=False, indent=2), False
    except ToolError as error:
        text, failed = str(error), True
    except sqlite3.Error as error:
        text, failed = f"The archive could not be read: {error}", True
    return {"content": [{"type": "text", "text": text}], "isError": failed}


def handle(message):
    """Answer one JSON-RPC message, or return None for notifications."""
    if not isinstance(message, dict) or not isinstance(message.get("method"), str):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request"}}
    if "id" not in message:
        return None
    method, params = message["method"], message.get("params") or {}
    reply = {"jsonrpc": "2.0", "id": message["id"]}

    def error(code, text):
        return {**reply, "error": {"code": code, "message": text}}

    if not isinstance(params, dict):
        return error(-32602, "params must be an object")
    if method == "initialize":
        asked = params.get("protocolVersion")
        return {**reply, "result": {
            "protocolVersion": asked if asked in PROTOCOLS else PROTOCOLS[0],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "prompt-db", "version": "1.0.0"},
            "instructions": INSTRUCTIONS,
        }}
    if method == "ping":
        return {**reply, "result": {}}
    if method == "tools/list":
        return {**reply, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name, args = params.get("name"), params.get("arguments") or {}
        if name not in HANDLERS:
            return error(-32602, f"Unknown tool: {name}")
        if not isinstance(args, dict):
            return error(-32602, "arguments must be an object")
        return {**reply, "result": call_tool(name, args)}
    return error(-32601, f"Unknown method: {method}")


def main():
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            reply = handle(json.loads(line))
        except json.JSONDecodeError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Invalid JSON"}}
        except Exception as error:  # one bad request must not end the session
            print(f"prompt-db: {error!r}", file=sys.stderr)
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32603, "message": "Internal error"}}
        if reply is not None:
            print(json.dumps(reply, ensure_ascii=False), flush=True)
