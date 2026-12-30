"""Theme and language, plus the translated texts."""
import json

from . import paths


DEFAULTS = {
    "is_dark_theme": False,
    "language": "en",
    "sort": "updated",
    "section": ["all", None],
    "collection": None,
    "splitter_sizes": [230, 390, 700],
    "window_size": [1320, 820],
    "window_maximized": False,
    "tray": True,  # keep running next to the clock when the window is closed
    "tray_told": False,
}


class Settings:
    def __init__(self):
        self.values = {k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULTS.items()}
        source = paths.settings_path() if paths.settings_path().exists() else paths.LEGACY_SETTINGS
        try:
            loaded = json.loads(source.read_text(encoding="utf-8-sig"))
            if isinstance(loaded, dict):
                self.values.update({k: loaded[k] for k in self.values if k in loaded})
        except (OSError, ValueError, TypeError):
            pass  # defaults are fine
        # Accept files saved by Windows editors that prepend a UTF-8 BOM.
        self.texts = json.loads(paths.TRANSLATIONS.read_text(encoding="utf-8-sig"))
        if self.values["language"] not in self.texts:
            self.values["language"] = "en"

    @property
    def dark(self):
        return bool(self.values["is_dark_theme"])

    @property
    def language(self):
        return self.values["language"]

    def get(self, key, default=None):
        return self.values.get(key, default)

    def set(self, key, value):
        self.values[key] = value
        path = paths.settings_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.values, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)

    def t(self, key, **values):
        text = self.texts[self.language][key]
        for name, value in values.items():
            text = text.replace("{" + name + "}", str(value))
        return text
