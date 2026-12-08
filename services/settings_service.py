"""Запоминаем выбранную тему (светлая/тёмная) в data/settings.json."""
import json

import config

_FILE = config.DATA_DIR / "settings.json"


def _load():
    try:
        with open(_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def get_theme():
    theme = _load().get("theme", "light")
    return theme if theme in ("light", "dark") else "light"


def set_theme(theme):
    data = _load()
    data["theme"] = theme
    try:
        with open(_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def get_lang():
    lang = _load().get("lang", "ru")
    return lang if lang in ("ru", "kk") else "ru"


def set_lang(lang):
    data = _load()
    data["lang"] = lang
    try:
        with open(_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError:
        pass
