"""Все настройки проекта в одном месте: пути, база данных, шрифт, цвета, подписи.

Хотите поменять цвет приложения или заменить картинку — делайте это здесь.
Цвета заданы парой (светлая тема, тёмная тема): CustomTkinter сам выберет нужный.
"""
import json
import os
import sys
from pathlib import Path

# ---------- Пути ----------
FROZEN = getattr(sys, "frozen", False)                       # True, когда это собранный EXE
BASE_DIR = Path(sys.executable).parent if FROZEN else Path(__file__).resolve().parent
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))      # где лежат картинки внутри EXE
DATA_DIR = BASE_DIR / "data"          # buildings.json, categories.json, settings.json
IMAGES_DIR = RESOURCE_DIR / "assets" / "images"
BACKGROUNDS_DIR = IMAGES_DIR / "backgrounds"   # сюда можно класть свои фото-фоны
ICONS_DIR = IMAGES_DIR / "icons"
EMPTY_DIR = IMAGES_DIR / "empty_states"
DB_PATH = BASE_DIR / "findit.db"


def _read_settings():
    try:
        with open(DATA_DIR / "settings.json", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


# Папка с фото. Если несколько ПК работают с одной базой (XAMPP), укажите в data/settings.json
# общую сетевую папку:  "uploads_dir": "\\\\ИМЯ-ПК\\findit_uploads"
UPLOADS_DIR = Path(_read_settings().get("uploads_dir") or BASE_DIR / "uploads")


def media_path(rel):
    """Путь к файлу по относительному пути из базы ('uploads/items/xxx.jpg')."""
    rel = str(rel).replace("\\", "/")
    if rel.startswith("uploads/"):
        return UPLOADS_DIR / rel[len("uploads/"):]
    return BASE_DIR / rel


# ---------- База данных ----------
# По умолчанию — файл SQLite рядом с программой.
# Для XAMPP (MySQL) добавьте в data/settings.json строку, например:
#   "db_url": "mysql+pymysql://root:@localhost:3306/findit?charset=utf8mb4"
# (нужны: pip install pymysql и база findit, созданная в phpMyAdmin)
DB_URL = os.environ.get("FINDIT_DB_URL") or _read_settings().get("db_url") or f"sqlite:///{DB_PATH.as_posix()}"

APP_NAME = "FindIt"
FONT_FAMILY = "Segoe UI"

# ---------- Картинки (чтобы заменить — положите свой файл по этому пути) ----------
IMG_AUTH_LOGIN = IMAGES_DIR / "illustrations" / "auth_login.png"
IMG_AUTH_REGISTER = IMAGES_DIR / "illustrations" / "auth_register.png"

# ---------- Цвета: (светлая, тёмная) ----------
COLORS = {
    "bg":           ("#F7F7F8", "#131316"),
    "surface":      ("#FFFFFF", "#1C1C21"),
    "surface_alt":  ("#EEEEF2", "#26262D"),
    "border":       ("#E7E7EB", "#2E2E36"),
    "hover":        ("#EEEEF2", "#26262D"),
    "text":         ("#1A1A1F", "#F2F2F5"),
    "text_soft":    ("#3F3F46", "#D0D0D8"),
    "muted":        ("#62626B", "#A0A0AB"),
    "accent":       ("#5B5BD6", "#6E6EEA"),
    "accent_hover": ("#4A4AC4", "#5C5CDA"),
    "accent_soft":  ("#ECECFB", "#26264A"),
    "accent_text":  ("#3E3EB0", "#A9A9FF"),
    "danger":       ("#B42318", "#F4A3A0"),
    "danger_btn":   ("#D92D20", "#E5534B"),
    "danger_hover": ("#B42318", "#C93F36"),
    "lost_bg":      ("#FDECEC", "#3A1F22"),
    "lost_fg":      ("#B42318", "#F4A3A0"),
    "found_bg":     ("#E6F6EC", "#17301F"),
    "found_fg":     ("#1B7A43", "#7ED6A0"),
    "warn_bg":      ("#FEF3E2", "#3A2B14"),
    "warn_fg":      ("#B54708", "#F5C27A"),
}

# ---------- Подписи ----------
KIND_LABELS = {"lost": "Потеряно", "found": "Найдено"}
STATUS_LABELS = {
    "active": "Активно",
    "in_progress": "В процессе возврата",
    "returned": "Возвращено",
}
