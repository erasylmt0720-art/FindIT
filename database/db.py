"""Подключение к базе данных через SQLAlchemy (SQLite по умолчанию, MySQL — через settings.json)."""
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

import config

engine = create_engine(config.DB_URL, echo=False, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """От этого класса наследуются все таблицы."""


def get_session():
    """Открыть сессию:  with get_session() as s: ..."""
    return SessionLocal()


def _backup_if_outdated():
    """Если файл SQLite создан старой версией программы (нет нужных колонок),
    переименовываем его в findit_old_backup.db и начинаем с чистой базы."""
    if not config.DB_URL.startswith("sqlite"):
        return
    insp = inspect(engine)
    if "users" not in insp.get_table_names():
        return
    cols = {c["name"] for c in insp.get_columns("users")}
    if "is_blocked" in cols:
        return
    engine.dispose()
    path = Path(config.DB_PATH)
    backup = path.with_name("findit_old_backup.db")
    if backup.exists():
        backup.unlink()
    path.rename(backup)


# Колонки, которые появились в новых версиях. Если база создана раньше — добавляем их сами,
# без потери данных (ALTER TABLE). Работает и для SQLite, и для MySQL (XAMPP).
NEW_USER_COLUMNS = {
    "verification_status": "VARCHAR(12) NOT NULL DEFAULT 'none'",
    "student_card_path": "VARCHAR(200) NULL",
    "verification_note": "VARCHAR(255) NOT NULL DEFAULT ''",
    "card_submitted_at": "DATETIME NULL",
    "verified_at": "DATETIME NULL",
}


def _migrate():
    insp = inspect(engine)
    if "users" not in insp.get_table_names():
        return
    have = {c["name"] for c in insp.get_columns("users")}
    missing = [(n, ddl) for n, ddl in NEW_USER_COLUMNS.items() if n not in have]
    if not missing:
        return
    with engine.begin() as conn:
        for name, ddl in missing:
            conn.execute(text(f"ALTER TABLE users ADD COLUMN {name} {ddl}"))
        # администраторы подтверждены автоматически; остальным нужно загрузить студенческий
        conn.execute(text("UPDATE users SET verification_status = 'approved' WHERE role = 'admin'"))


def init_db():
    """Создать таблицы (если их нет) и обновить категории из data/categories.json."""
    from database import models  # noqa: F401  (нужно, чтобы таблицы зарегистрировались)
    _backup_if_outdated()
    Base.metadata.create_all(engine)
    _migrate()

    from services import catalog_service
    catalog_service.sync_categories()
