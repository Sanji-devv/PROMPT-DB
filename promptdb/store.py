"""Prompt storage on SQLite. No UI code here: the app and the AI server share it."""
import json
import sqlite3
import unicodedata
from collections import Counter
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

KINDS = ("image", "video", "audio", "chat", "system", "code", "writing", "other")
NEGATIVE_KINDS = ("image", "video")
SORTS = ("updated", "created", "used", "title")

# Fields the user writes; everything except "favorite" and usage stats is kept in the history.
CONTENT_FIELDS = ("title", "kind", "body", "negative", "description", "tags", "image_path", "model", "notes",
                  "collection")

SCHEMA = """
CREATE TABLE IF NOT EXISTS prompts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    kind TEXT NOT NULL,
    body TEXT NOT NULL,
    negative TEXT NOT NULL,
    description TEXT NOT NULL,
    tags TEXT NOT NULL,
    image_path TEXT NOT NULL,
    model TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    collection TEXT NOT NULL DEFAULT '',
    favorite INTEGER NOT NULL DEFAULT 0,
    use_count INTEGER NOT NULL DEFAULT 0,
    last_used_at TEXT NOT NULL DEFAULT '',
    deleted_at TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prompt_id INTEGER NOT NULL REFERENCES prompts(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    saved_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS versions_by_prompt ON versions(prompt_id);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


@dataclass
class Prompt:
    id: int
    title: str
    kind: str = "other"
    body: str = ""
    negative: str = ""
    description: str = ""
    tags: list = field(default_factory=list)
    image_path: str = ""
    model: str = ""
    notes: str = ""
    collection: str = ""
    favorite: bool = False
    use_count: int = 0
    last_used_at: str = ""
    deleted_at: str = ""  # set while the prompt is in the trash
    created_at: str = ""
    updated_at: str = ""


@dataclass
class Version:
    id: int
    saved_at: str
    content: dict


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def fold(text: str) -> str:
    """Normalise for search: case, accents and the Turkish dotted/dotless i."""
    text = text.replace("İ", "i").replace("I", "i").replace("ı", "i")
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def search_words(query: str) -> list:
    return [word for word in (w.lstrip("#") for w in fold(query).split()) if word]


def find_words(text: str, words) -> list:
    """Where the search words occur, as (start, end) positions in the original text."""
    if not words:
        return []
    folded, origin = [], []
    for position, char in enumerate(text):
        for each in fold(char):  # one character can fold to none or to several
            folded.append(each)
            origin.append(position)
    folded, spans = "".join(folded), []
    for word in words:
        at = folded.find(word)
        while at >= 0:
            spans.append((origin[at], origin[at + len(word) - 1] + 1))
            at = folded.find(word, at + len(word))
    return sorted(spans)


def clean_tags(tags) -> list:
    if isinstance(tags, str):
        tags = tags.split(",")
    result, seen = [], set()
    for tag in tags or []:
        tag = str(tag).strip().lstrip("#").strip()
        if tag and fold(tag) not in seen:
            seen.add(fold(tag))
            result.append(tag)
    return result


def clean(data: dict) -> dict:
    """Validate user content and fill in the defaults. Raises ValueError."""
    kind = data.get("kind") or "other"
    if kind not in KINDS:
        raise ValueError(f"Unknown kind: {kind}")
    result = {"kind": kind, "tags": clean_tags(data.get("tags"))}
    for key in ("title", "body", "negative", "description", "image_path", "model", "notes"):
        result[key] = str(data.get(key) or "")
    result["title"] = result["title"].strip()
    result["collection"] = " ".join(str(data.get("collection") or "").split())
    if not result["title"]:
        raise ValueError("A prompt needs a title")
    if not any(result[k].strip() for k in ("body", "negative", "image_path")):
        raise ValueError("A prompt needs some content")
    return result


def list_backups(folder) -> list:
    """Backup files, newest first."""
    return sorted(Path(folder).glob("prompts-*.db"), reverse=True)


class Store:
    def __init__(self, path, readonly=False):
        self.path = Path(path)
        if readonly:
            self.db = sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)
        else:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.db = sqlite3.connect(self.path, timeout=5)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        if not readonly:
            self.db.executescript(SCHEMA)
            self._ensure_columns()

    def _ensure_columns(self):
        """Upgrade older prompts.db files safely without losing data."""
        existing = {row["name"] for row in self.db.execute("PRAGMA table_info(prompts)")}
        migrations = (
            ("model", "TEXT NOT NULL DEFAULT ''"),
            ("notes", "TEXT NOT NULL DEFAULT ''"),
            ("collection", "TEXT NOT NULL DEFAULT ''"),
            ("use_count", "INTEGER NOT NULL DEFAULT 0"),
            ("last_used_at", "TEXT NOT NULL DEFAULT ''"),
            ("deleted_at", "TEXT NOT NULL DEFAULT ''"),
        )
        with self.db:
            for col, spec in migrations:
                if col not in existing:
                    self.db.execute(f"ALTER TABLE prompts ADD COLUMN {col} {spec}")

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    # --- reading ---

    @staticmethod
    def _prompt(row) -> Prompt:
        data = dict(row)
        data["tags"] = json.loads(data["tags"])
        data["favorite"] = bool(data["favorite"])
        return Prompt(**data)

    def _all(self, trashed=False, collection=None):
        # Filtered here, not in SQL: older files opened read-only have no deleted_at column.
        prompts = [self._prompt(r) for r in self.db.execute("SELECT * FROM prompts ORDER BY id")]
        return [p for p in prompts if bool(p.deleted_at) == trashed
                and (not collection or fold(p.collection) == fold(collection))]

    def list(self, query="", kind=None, tag=None, favorite=False, sort="updated", trashed=False,
             collection=None) -> list:
        """Every word of the query must appear somewhere; title matches come first.

        tag is one tag or several; with several, a prompt needs all of them.
        trashed lists the trash instead of the archive.
        """
        prompts = self._all(trashed, collection)
        if kind:
            prompts = [p for p in prompts if p.kind == kind]
        if favorite:
            prompts = [p for p in prompts if p.favorite]
        if tag:
            wanted = {fold(name) for name in ([tag] if isinstance(tag, str) else tag)}
            prompts = [p for p in prompts if wanted <= {fold(t) for t in p.tags}]
        if sort == "title":
            prompts.sort(key=lambda p: (fold(p.title), p.id))
        elif sort == "used":
            prompts.sort(key=lambda p: (p.use_count, p.last_used_at, p.updated_at, p.id), reverse=True)
        else:
            attribute = "created_at" if sort == "created" else "updated_at"
            prompts.sort(key=lambda p: (getattr(p, attribute), p.id), reverse=True)

        words = search_words(query)
        if words:
            def text(p):
                return fold("\n".join((p.title, p.description, p.model, p.notes, p.collection,
                                       " ".join(p.tags), p.body, p.negative)))
            prompts = [p for p in prompts if all(w in haystack for haystack in [text(p)] for w in words)]
            prompts.sort(key=lambda p: not all(w in fold(p.title) for w in words))
        return prompts

    def get(self, prompt_id):
        row = self.db.execute("SELECT * FROM prompts WHERE id = ?", (prompt_id,)).fetchone()
        return self._prompt(row) if row else None

    def kind_counts(self, collection=None) -> dict:
        return dict(Counter(p.kind for p in self._all(collection=collection)))

    def tag_counts(self, collection=None) -> dict:
        return self._count(tag for p in self._all(collection=collection) for tag in p.tags)

    def collection_counts(self) -> dict:
        return self._count(p.collection for p in self._all() if p.collection)

    @staticmethod
    def _count(names):
        """Count names, treating different spellings of one name (İş, iş) as the same."""
        shown, counts = {}, Counter()
        for name in names:
            shown.setdefault(fold(name), name)
            counts[fold(name)] += 1
        return {shown[key]: counts[key] for key in sorted(counts)}

    # --- writing ---

    def create(self, data: dict) -> Prompt:
        return self.get(self.create_many([data])[0])

    def create_many(self, items) -> list:
        """Add all items or none of them."""
        ids = []
        with self.db:
            for data in items:
                content, stamp = clean(data), now()
                columns = ", ".join(CONTENT_FIELDS)
                placeholders = ",".join("?" for _ in CONTENT_FIELDS)
                cursor = self.db.execute(
                    f"INSERT INTO prompts ({columns}, favorite, use_count, last_used_at, created_at, updated_at)"
                    f" VALUES ({placeholders},?,?,?,?,?)",
                    (*self._values(content), int(bool(data.get("favorite"))),
                     int(data.get("use_count") or 0), str(data.get("last_used_at") or ""),
                     data.get("created_at") or stamp, data.get("updated_at") or stamp))
                ids.append(cursor.lastrowid)
        return ids

    @staticmethod
    def _values(content):
        return [json.dumps(content[k], ensure_ascii=False) if k == "tags" else content[k]
                for k in CONTENT_FIELDS]

    @staticmethod
    def _content(prompt):
        return {k: getattr(prompt, k) for k in CONTENT_FIELDS}

    def update(self, prompt_id, data: dict) -> Prompt:
        self.update_many({prompt_id: data})
        return self.get(prompt_id)

    def update_many(self, changes: dict):
        """Apply {id: data} to all of the prompts or to none of them."""
        with self.db:
            for prompt_id, data in changes.items():
                self._update(prompt_id, data)

    def _update(self, prompt_id, data):
        current = self.get(prompt_id)
        if current is None:
            raise KeyError(prompt_id)
        before = self._content(current)
        after = clean({**before, **data})
        if after != before:
            self.db.execute("INSERT INTO versions (prompt_id, content, saved_at) VALUES (?,?,?)",
                            (prompt_id, json.dumps(before, ensure_ascii=False), current.updated_at))
            columns = ", ".join(f"{k} = ?" for k in CONTENT_FIELDS)
            self.db.execute(f"UPDATE prompts SET {columns}, updated_at = ? WHERE id = ?",
                            (*self._values(after), now(), prompt_id))
        if "favorite" in data:
            self.db.execute("UPDATE prompts SET favorite = ? WHERE id = ?",
                            (int(bool(data["favorite"])), prompt_id))

    def set_favorite(self, prompt_id, favorite: bool):
        with self.db:
            self.db.execute("UPDATE prompts SET favorite = ? WHERE id = ?", (int(bool(favorite)), prompt_id))

    def mark_used(self, *prompt_ids):
        """Record that the user copied these prompts (without adding a history version)."""
        with self.db:
            self.db.executemany(
                "UPDATE prompts SET use_count = use_count + 1, last_used_at = ? WHERE id = ?",
                [(now(), i) for i in prompt_ids],
            )

    def set_image_paths(self, changes: dict):
        """Point {id: path} at moved files. The image is the same, so no version is kept."""
        with self.db:
            self.db.executemany("UPDATE prompts SET image_path = ? WHERE id = ?",
                                [(path, prompt_id) for prompt_id, path in changes.items()])

    def map_image_paths(self, change):
        """Rewrite every cover path, in the history too, with change(path) -> path."""
        with self.db:
            for prompt_id, path in self.db.execute("SELECT id, image_path FROM prompts").fetchall():
                if change(path) != path:
                    self.db.execute("UPDATE prompts SET image_path = ? WHERE id = ?", (change(path), prompt_id))
            for version_id, content in self.db.execute("SELECT id, content FROM versions").fetchall():
                content = json.loads(content)
                path = content.get("image_path", "")
                if change(path) != path:
                    content["image_path"] = change(path)
                    self.db.execute("UPDATE versions SET content = ? WHERE id = ?",
                                    (json.dumps(content, ensure_ascii=False), version_id))

    def merge(self, keep_id, other_ids):
        """Keep one prompt, add what it lacks from the others, and move those to the trash."""
        keep, others = self.get(keep_id), [self.get(i) for i in other_ids]
        data = {"tags": keep.tags + [tag for p in others for tag in p.tags],
                "favorite": keep.favorite or any(p.favorite for p in others)}
        for key in ("description", "notes", "model", "collection", "image_path"):
            if not getattr(keep, key):
                data[key] = next((getattr(p, key) for p in others if getattr(p, key)), "")
        with self.db:
            self._update(keep_id, data)
            self.db.executemany("UPDATE prompts SET deleted_at = ? WHERE id = ?", [(now(), i) for i in other_ids])

    def trash(self, *prompt_ids):
        with self.db:
            self.db.executemany("UPDATE prompts SET deleted_at = ? WHERE id = ?", [(now(), i) for i in prompt_ids])

    def untrash(self, *prompt_ids):
        with self.db:
            self.db.executemany("UPDATE prompts SET deleted_at = '' WHERE id = ?", [(i,) for i in prompt_ids])

    def delete(self, *prompt_ids):
        """Delete for good, with the history."""
        with self.db:
            self.db.executemany("DELETE FROM prompts WHERE id = ?", [(i,) for i in prompt_ids])

    # --- history ---

    def versions(self, prompt_id) -> list:
        rows = self.db.execute("SELECT * FROM versions WHERE prompt_id = ? ORDER BY id DESC", (prompt_id,))
        return [Version(r["id"], r["saved_at"], json.loads(r["content"])) for r in rows]

    def restore(self, version_id) -> Prompt:
        """Bring an old version back. The current text goes into the history first."""
        row = self.db.execute("SELECT * FROM versions WHERE id = ?", (version_id,)).fetchone()
        if row is None:
            raise KeyError(version_id)
        return self.update(row["prompt_id"], json.loads(row["content"]))

    # --- meta and backups ---

    def meta(self, key, default=None):
        row = self.db.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row[0] if row else default

    def set_meta(self, key, value):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (key, str(value)))

    def backup(self, folder, keep=10) -> Path:
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"prompts-{datetime.now():%Y%m%d-%H%M%S-%f}.db"
        with closing(sqlite3.connect(target)) as copy:
            self.db.backup(copy)
        if keep:
            for old in list_backups(folder)[keep:]:
                old.unlink()
        return target

    def restore_backup(self, path, folder):
        """Replace the whole archive with a backup. The current one is backed up first."""
        with Store(path, readonly=True) as source:
            source.check()
            # keep=None: clearing old backups now could remove the one being restored.
            self.backup(folder, keep=None)
            migrated = self.meta("legacy_migrated")
            source.db.backup(self.db)
        self.db.executescript(SCHEMA)
        self._ensure_columns()
        if migrated:
            self.set_meta("legacy_migrated", migrated)

    def check(self):
        """Raise sqlite3.Error if this is not a healthy archive."""
        result = self.db.execute("PRAGMA quick_check").fetchone()[0]
        if result != "ok":
            raise sqlite3.DatabaseError(result)
        self._all()

    def backup_daily(self, folder, keep=10):
        if not any(Path(folder).glob(f"prompts-{datetime.now():%Y%m%d}-*.db")):
            self.backup(folder, keep)
