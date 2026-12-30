"""Import, export and the one-time move from the old prompts_data.json."""
import csv
import html
import io
import json
import re
import sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path

from .store import KINDS, Store, clean, fold

FORMATS = ("json", "md", "html", "csv", "xml", "yaml", "txt")
EXPORT_FIELDS = ("title", "kind", "model", "description", "notes", "collection", "tags", "body", "negative",
                 "image_path", "favorite", "use_count", "last_used_at", "created_at", "updated_at")


def _is_legacy(item):
    return "prompt" in item or "negative_prompt" in item


def _from_legacy(item):
    title = str(item.get("title") or "").strip()
    return {
        "title": title or "Untitled",
        # The old app only knew image prompts; Suno makes music.
        "kind": "audio" if re.search(r"\bsuno\b", title, re.IGNORECASE) else "image",
        "body": item.get("prompt"),
        "negative": item.get("negative_prompt"),
        "image_path": item.get("image_path"),
    }


def parse_import(text: str) -> list:
    """Read an exported or old-style JSON file. Raises ValueError if any item is unusable."""
    data = json.loads(text)
    if isinstance(data, dict):
        data = data.get("prompts")
    if not isinstance(data, list) or not all(isinstance(i, dict) for i in data):
        raise ValueError("Not a list of prompts")
    items = []
    for item in data:
        item = _from_legacy(item) if _is_legacy(item) else dict(item)
        if item.get("kind") not in KINDS:
            item["kind"] = "other"
        items.append({**item, **clean(item)})
    return items


def read_import_file(path) -> list:
    """JSON files and the app's own .db backups."""
    path = Path(path)
    if path.suffix.lower() == ".db":
        try:
            with Store(path, readonly=True) as source:
                return [as_dict(p) for p in source.list()]
        except sqlite3.Error as error:
            raise ValueError(str(error)) from error
    return parse_import(path.read_text(encoding="utf-8-sig"))


def _identity(item):
    return item["title"], item["body"], item["negative"]


def new_items(store: Store, items) -> list:
    """The items that are not in the store yet, without repeats."""
    seen = {(p.title, p.body, p.negative) for p in store.list()}
    fresh = []
    for item in items:
        if _identity(item) not in seen:
            seen.add(_identity(item))
            fresh.append(item)
    return fresh


def same_titles(store: Store, items) -> int:
    """How many items share a title with a stored prompt."""
    titles = {fold(p.title) for p in store.list()}
    return sum(fold(item["title"]) in titles for item in items)


def import_prompts(store: Store, items) -> int:
    """Add the prompts that are not in the store yet. Returns how many were added."""
    return len(store.create_many(new_items(store, items)))


def migrate_legacy(store: Store, path) -> int:
    """Copy the old JSON archive in, once. The old file is never modified."""
    path = Path(path)
    if store.meta("legacy_migrated") or not path.exists():
        return 0
    added = import_prompts(store, parse_import(path.read_text(encoding="utf-8-sig")))
    store.set_meta("legacy_migrated", "1")
    return added


def as_dict(prompt) -> dict:
    return {key: getattr(prompt, key) for key in EXPORT_FIELDS}


def _flat(prompt):
    data = as_dict(prompt)
    data["tags"] = ", ".join(data["tags"])
    data["favorite"] = "true" if data["favorite"] else "false"
    return data


def export(prompts, fmt: str) -> str:
    return {"json": _json, "md": _markdown, "html": _html, "csv": _csv,
            "xml": _xml, "yaml": _yaml, "txt": _text}[fmt](prompts)


def _json(prompts):
    return json.dumps([as_dict(p) for p in prompts], indent=2, ensure_ascii=False)


def _fence(text):
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    mark = "`" * max(3, longest + 1)
    return f"{mark}text\n{text}\n{mark}\n"


def _markdown(prompts):
    parts = ["# PROMPT DB\n"]
    for p in prompts:
        parts.append(f"## {p.title}\n")
        parts.append(f"- kind: {p.kind}" + (f"\n- model: {p.model}" if p.model else "")
                     + (f"\n- collection: {p.collection}" if p.collection else "")
                     + (f"\n- tags: {', '.join(p.tags)}" if p.tags else "") + "\n")
        if p.description:
            parts.append(p.description + "\n")
        if p.body:
            parts.append(_fence(p.body))
        if p.negative:
            parts.append("Negative:\n\n" + _fence(p.negative))
        if p.notes:
            parts.append("Notes:\n\n" + _fence(p.notes))
    return "\n".join(parts)


def _html(prompts):
    e = html.escape
    rows = []
    for p in prompts:
        tags = " ".join(f"#{e(t)}" for t in p.tags)
        rows.append(f"<article><h2>{e(p.title)}</h2><p class=meta>{e(p.kind)} {e(p.model)} {tags}</p>"
                    + (f"<p>{e(p.description)}</p>" if p.description else "")
                    + (f"<pre>{e(p.body)}</pre>" if p.body else "")
                    + (f"<h3>Negative</h3><pre>{e(p.negative)}</pre>" if p.negative else "")
                    + (f"<h3>Notes</h3><pre>{e(p.notes)}</pre>" if p.notes else "")
                    + "</article>")
    return ("<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\"><title>PROMPT DB</title><style>"
            "body{font:16px/1.5 'Segoe UI',sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem;color:#1b2a3a}"
            "article{border-top:1px solid #cbd4db;padding:1rem 0}.meta{color:#5b6b7a}"
            "pre{white-space:pre-wrap;background:#e9edf0;padding:1rem}</style></head><body>\n"
            "<h1>PROMPT DB</h1>\n" + "\n".join(rows) + "\n</body></html>\n")


def _csv(prompts):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=EXPORT_FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(_flat(p) for p in prompts)
    return out.getvalue()


def _xml(prompts):
    illegal = re.compile("[^\t\n\r\u0020-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")
    root = ET.Element("prompts")
    for p in prompts:
        node = ET.SubElement(root, "prompt")
        for key, value in _flat(p).items():
            ET.SubElement(node, key).text = illegal.sub("", str(value))
    ET.indent(root)
    return '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def _yaml(prompts):
    # JSON values are valid YAML, which spares us a dependency and all quoting rules.
    lines = []
    for p in prompts:
        for i, (key, value) in enumerate(as_dict(p).items()):
            lines.append(f"{'- ' if i == 0 else '  '}{key}: {json.dumps(value, ensure_ascii=False)}")
    return "\n".join(lines or ["[]"]) + "\n"


def _text(prompts):
    blocks = []
    for p in prompts:
        block = f"=== {p.title} ===\n{p.body}\n"
        if p.negative:
            block += f"\nNegative: {p.negative}\n"
        if p.notes:
            block += f"\nNotes: {p.notes}\n"
        blocks.append(block)
    return "\n".join(blocks)
