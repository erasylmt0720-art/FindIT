"""Автопроверка FindIt:  python tools/smoke_test.py
Работает на ВРЕМЕННОЙ базе (ваши данные не трогает). Проверяет сервисы, потом открывает окно,
входит и по очереди открывает все страницы. Для каждого шага печатает OK или FAIL с ошибкой."""
import os
import sys
import tempfile
import traceback
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["FINDIT_DB_URL"] = "sqlite:///" + (Path(tempfile.mkdtemp()) / "test.db").as_posix()

problems = []
state = {}


def step(name, fn):
    try:
        fn()
        print("  OK    ", name)
    except Exception:
        problems.append(name)
        print("  FAIL  ", name)
        traceback.print_exc()


from database.db import init_db  # noqa: E402
from services import (admin_service, auth_service, chat_service, item_service,  # noqa: E402
                      matching_service, notification_service, verification_service)

print("\n== Сервисы (без окна) ==")
init_db()


def t_register():
    state["a"], err = auth_service.register("Админ Тест", "admin1", "password1", "password1", "@a")
    assert not err, err
    state["b"], err = auth_service.register("Студент Тест", "student1", "password1", "password1", "@b")
    assert not err, err
    assert state["a"].role == "admin"
    assert verification_service.is_verified(state["a"])          # админ подтверждён сразу
    assert not verification_service.is_verified(state["b"])      # студент — нет


def t_verify():
    try:   # без подтверждения добавлять вещи нельзя
        item_service.create_item(state["b"].id, "lost", "Тест", "other", "", date.today(), "uk1")
        raise AssertionError("неподтверждённый пользователь создал объявление!")
    except PermissionError:
        pass
    from PIL import Image
    pic = Path(tempfile.mkdtemp()) / "card.png"
    Image.new("RGB", (300, 190), (200, 220, 255)).save(pic)
    user = verification_service.submit_card(state["b"].id, str(pic))
    assert user.verification_status == "pending"
    assert [u.id for u in verification_service.list_pending(state["a"].id)] == [state["b"].id]
    verification_service.reject(state["a"].id, state["b"].id, "размыто")
    assert auth_service.get_user(state["b"].id).verification_status == "rejected"
    verification_service.submit_card(state["b"].id, str(pic))
    verification_service.approve(state["a"].id, state["b"].id)
    state["b"] = auth_service.get_user(state["b"].id)
    assert verification_service.is_verified(state["b"])
    try:   # корпус обязателен
        item_service.create_item(state["b"].id, "lost", "Без корпуса", "other", "", date.today(), None)
        raise AssertionError("объявление без корпуса создалось!")
    except ValueError:
        pass


def t_login():
    user, err = auth_service.login("admin1", "password1")
    assert user and not err, err
    user, err = auth_service.login("admin1", "wrong")
    assert user is None


def t_items():
    state["lost"] = item_service.create_item(state["a"].id, "lost", "AirPods Pro", "headphones",
                                             "Белый кейс", date.today(), "uk1", "Аудитория 214")
    state["found"] = item_service.create_item(state["b"].id, "found", "Белые наушники", "headphones",
                                              "Нашёл у гардероба", date.today(), "uk1", "Гардероб",
                                              "царапина", None, "Какая наклейка?", "звезда")
    assert len(item_service.search_items("наушники")) >= 1
    assert item_service.get_stats()["lost"] == 1


def t_match():
    m = matching_service.matches_for_item(state["lost"])
    assert m, "совпадений нет"
    print("         найдено совпадение:", m[0][1], "%", m[0][2])
    assert notification_service.unread_count(state["a"].id) >= 1


def t_social():
    assert item_service.toggle_favorite(state["a"].id, state["found"]) is True
    item_service.report_item(state["a"].id, state["found"], "тест жалобы")
    assert item_service.verify_owner(state["a"].id, state["found"], "Звезда") is True
    item_service.set_status(state["b"].id, state["found"], "returned")
    assert item_service.returned_history(state["a"].id)


def t_chat():
    conv = chat_service.get_or_create_conversation(state["a"].id, state["b"].id, state["found"])
    state["conv"] = conv
    chat_service.send_message(conv, state["a"].id, "Привет!")
    assert chat_service.unread_total(state["b"].id) == 1
    assert chat_service.get_messages(conv, state["b"].id)
    assert chat_service.list_conversations(state["b"].id)


def t_admin():
    assert admin_service.overview(state["a"].id)["users"] == 2
    admin_service.chart_data(state["a"].id)
    admin_service.list_users(state["a"].id)
    admin_service.list_reports(state["a"].id)
    try:
        admin_service.overview(state["b"].id)
        raise AssertionError("обычный пользователь получил доступ к админке!")
    except PermissionError:
        pass


for name, fn in (("регистрация", t_register), ("вход", t_login),
                 ("подтверждение студбилетом", t_verify), ("объявления и поиск", t_items),
                 ("Smart Matching", t_match), ("избранное, жалоба, проверка владельца", t_social),
                 ("чат", t_chat), ("админ-функции и защита доступа", t_admin)):
    step(name, fn)

print("\n== Окно ==")
try:
    from app import App
    app = App()
    app.update()
    step("экран входа", app.update)
    step("экран регистрации", lambda: (app.show_register(), app.update()))
    step("экран подтверждения", lambda: (setattr(app, "user", state["b"]), app.show_verification(keep_user=True),
                                         app.update()))
    step("вход в приложение (главная)", lambda: (app.on_login(state["a"]), app.update()))
    pages = [("lost_found", {}), ("add_item", {"kind": "lost"}), ("add_item", {"kind": "found"}),
             ("add_item", {"item_id": state["lost"]}), ("item_details", {"item_id": state["lost"]}),
             ("item_details", {"item_id": state["found"]}), ("matching", {}), ("chat", {}),
             ("chat", {"conv_id": state["conv"]}), ("notifications", {}), ("profile", {}),
             ("profile", {"tab": "Избранное"}), ("profile", {"tab": "История"}),
             ("profile", {"tab": "Настройки"}), ("admin", {}), ("admin", {"tab": "Пользователи"}),
             ("admin", {"tab": "Объявления"}), ("admin", {"tab": "Жалобы"}),
             ("admin", {"tab": "Категории"}), ("admin", {"tab": "verify"}), ("dashboard", {})]
    for key, kw in pages:
        step(f"страница {key} {kw or ''}",
             lambda key=key, kw=kw: (app.navigate(key, **kw), app.update()))
    step("смена темы", lambda: (app.toggle_theme(), app.update(), app.toggle_theme(), app.update()))
    step("выход из аккаунта", lambda: (app.logout(), app.update()))
    app.destroy()
except Exception:
    problems.append("запуск окна")
    print("  FAIL   запуск окна")
    traceback.print_exc()

print("\n" + ("ВСЁ РАБОТАЕТ ✔" if not problems else f"ЕСТЬ ОШИБКИ ({len(problems)}): " + "; ".join(problems)))
print("Если есть FAIL — скопируйте текст выше и пришлите.")
