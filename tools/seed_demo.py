"""Демо-данные: два студента, объявления, переписка. Нужно, чтобы было что показать.
Запуск:  python tools/seed_demo.py
Входы:   demo / demo12345 (администратор, если база была пустой)   и   anna / demo12345"""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database.db import init_db  # noqa: E402
from services import auth_service, chat_service, item_service  # noqa: E402

init_db()


def user(name, username, contact):
    u, err = auth_service.register(name, username, "demo12345", "demo12345", contact)
    if err and "занят" not in err:
        sys.exit(err)
    return u or auth_service.login(username, "demo12345")[0]


demo = user("Демо Студент", "demo", "@demo_student")
anna = user("Анна Сергеева", "anna", "@anna_s")

# демо-аккаунты сразу считаем подтверждёнными (настоящие студенты загружают студенческий билет)
from database.db import get_session  # noqa: E402
from database.models import User  # noqa: E402
with get_session() as s:
    for u in (demo, anna):
        s.get(User, u.id).verification_status = "approved"
    s.commit()
demo, anna = auth_service.get_user(demo.id), auth_service.get_user(anna.id)
today = date.today()

items = [
    (demo, "lost",  "AirPods Pro",            "headphones", "uk1", "Аудитория 214", 0, "Белый кейс, на нём наклейка", "", ""),
    (anna, "found", "Белые наушники в кейсе", "headphones", "uk1", "Гардероб",      0, "Нашла рядом с гардеробом", "Царапина на крышке", ("Какая наклейка на кейсе?", "звезда")),
    (demo, "lost",  "Ключи с синим брелоком", "keys",       "uk4", "Библиотека",    1, "Три ключа и домофонный", "", ""),
    (anna, "found", "Студенческий билет",     "documents",  "uk2", "Холл 1 этажа",  2, "Билет на имя студента", "", ""),
    (anna, "lost",  "Чёрный рюкзак",          "bags",       "uk5", "Столовая",      3, "Рюкзак с ноутбуком", "Брелок-панда", ""),
    (demo, "found", "Кошелёк коричневый",     "wallets",    "uk7", "Лестница",      4, "Кожаный, пустой", "", ""),
]
ids = []
for owner, kind, title, cat, building, place, days, desc, extra, ctrl in items:
    q, a = ctrl if ctrl else ("", "")
    ids.append(item_service.create_item(owner.id, kind, title, cat, desc, today - timedelta(days=days),
                                        building, place, extra, None, q, a))

# одно возвращённое объявление и небольшая переписка
item_service.set_status(demo.id, ids[5], "returned")
conv = chat_service.get_or_create_conversation(anna.id, demo.id, ids[0])
chat_service.send_message(conv, anna.id, "Привет! Кажется, я нашла твои наушники у гардероба.")
chat_service.send_message(conv, demo.id, "Здорово! Можно забрать сегодня после пар?")
print("Готово! Входы: demo / demo12345  и  anna / demo12345")
