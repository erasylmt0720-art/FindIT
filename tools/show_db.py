"""Показывает содержимое базы (пароли не показываются).  python tools/show_db.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402

from database.db import get_session, init_db  # noqa: E402
from database.models import Item, User  # noqa: E402

init_db()
with get_session() as s:
    print("ПОЛЬЗОВАТЕЛИ")
    for u in s.scalars(select(User)):
        print(f"  #{u.id}  {u.username:<15} {u.role:<6} {u.name}")
    print("ОБЪЯВЛЕНИЯ")
    for i in s.scalars(select(Item).order_by(Item.id)):
        print(f"  #{i.id}  {i.kind:<5} {i.status:<12} {i.title}")
