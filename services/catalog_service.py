"""Корпуса и категории читаются из JSON-файлов в папке data/.
Меняете файл — перезапускаете приложение — список обновился везде.
Категориями можно управлять и из админ-панели (она тоже пишет в categories.json)."""
import json
import secrets

from sqlalchemy import select

import config
from services import i18n


def _read_json(filename):
    for folder in (config.DATA_DIR, config.RESOURCE_DIR / "data"):
        try:
            with open(folder / filename, encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            continue
    return []


def _write_json(filename, data):
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(config.DATA_DIR / filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _label(entry, fallback=""):
    """Название в текущем языке (если казахского нет — русское)."""
    if i18n.get_lang() == "kk" and entry.get("name_kk"):
        return entry["name_kk"]
    return entry.get("name", fallback)


# ---------- Корпуса ----------
def get_buildings():
    """[{"id": "uk1", "name": "...", "name_kk": "...", "address": "..."}, ...]"""
    return _read_json("buildings.json")


def building_label(building):
    return _label(building)


def get_building_name(building_id):
    if not building_id:
        return i18n.tr("Корпус не указан")
    for b in get_buildings():
        if b.get("id") == building_id:
            return _label(b, "—")
    return i18n.tr("Неизвестный корпус")


# ---------- Категории ----------
def get_categories():
    return _read_json("categories.json")


def category_names():
    return [_label(c) for c in get_categories() if c.get("name")]


def category_label(code, fallback=""):
    for c in get_categories():
        if c.get("id") == code:
            return _label(c, fallback)
    return fallback


def code_by_name(name):
    """Код категории по названию (русскому или казахскому)."""
    for c in get_categories():
        if name in (c.get("name"), c.get("name_kk")):
            return c.get("id")
    return None


def sync_categories():
    """Привести таблицу categories в соответствие с data/categories.json."""
    from database.db import get_session
    from database.models import Category

    with get_session() as s:
        for entry in get_categories():
            code, name = entry.get("id"), entry.get("name")
            if not code or not name:
                continue
            cat = s.scalar(select(Category).where(Category.code == code))
            if cat:
                cat.name = name
            else:
                s.add(Category(code=code, name=name))
        s.commit()


def add_category(name):
    cats = get_categories()
    cats.append({"id": "c" + secrets.token_hex(3), "name": name, "name_kk": name})
    _write_json("categories.json", cats)
    sync_categories()


def rename_category(code, new_name):
    cats = get_categories()
    for c in cats:
        if c.get("id") == code:
            if i18n.get_lang() == "kk":
                c["name_kk"] = new_name
            else:
                c["name"] = new_name
    _write_json("categories.json", cats)
    sync_categories()


def remove_category(code):
    _write_json("categories.json", [c for c in get_categories() if c.get("id") != code])
    from database.db import get_session
    from database.models import Category
    with get_session() as s:
        cat = s.scalar(select(Category).where(Category.code == code))
        if cat:
            s.delete(cat)
            s.commit()
