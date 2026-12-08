"""Регистрация, вход, профиль. Пароли хранятся только в виде bcrypt-хеша."""
import re
import time

import bcrypt
from sqlalchemy import func, select

from database.db import get_session
from database.models import User
from services import image_service
from services.i18n import tr

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.]{3,30}$")
MAX_ATTEMPTS, WINDOW_SEC = 5, 300
_failed = {}  # логин -> список времён неудачных попыток (защита от подбора пароля)


def _hash(password):
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _check_password_rules(password, password2):
    if len(password) < 8:
        return tr("Пароль должен быть не короче 8 символов")
    if len(password.encode("utf-8")) > 72:
        return tr("Пароль слишком длинный (максимум 72 байта)")
    if password != password2:
        return tr("Пароли не совпадают")
    return None


def register(name, username, password, password2, contact):
    """Возвращает (user, None) при успехе или (None, "текст ошибки")."""
    name, username, contact = name.strip(), username.strip(), contact.strip()
    if len(name) < 2 or len(name) > 60:
        return None, tr("Имя: от 2 до 60 символов")
    if not USERNAME_RE.match(username):
        return None, tr("Логин: 3–30 символов, латиница, цифры, «_» и «.»")
    error = _check_password_rules(password, password2)
    if error:
        return None, error
    if not contact or len(contact) > 100:
        return None, tr("Укажите контакт для связи (до 100 символов)")

    with get_session() as s:
        if s.scalar(select(User).where(func.lower(User.username) == username.lower())):
            return None, tr("Этот логин уже занят")
        is_first_user = (s.scalar(select(func.count(User.id))) or 0) == 0
        user = User(name=name, username=username, password_hash=_hash(password), contact=contact,
                    role="admin" if is_first_user else "user",  # первый пользователь = админ
                    verification_status="approved" if is_first_user else "none")
        s.add(user)
        s.commit()
        return user, None


def login(username, password):
    """Возвращает (user, None) или (None, "текст ошибки")."""
    key = username.strip().lower()
    if not key or not password:
        return None, tr("Введите логин и пароль")
    now = time.time()
    attempts = [t for t in _failed.get(key, []) if now - t < WINDOW_SEC]
    if len(attempts) >= MAX_ATTEMPTS:
        return None, tr("Слишком много попыток входа. Подождите несколько минут")

    with get_session() as s:
        user = s.scalar(select(User).where(func.lower(User.username) == key))
        ok = user and bcrypt.checkpw(password.encode("utf-8"), user.password_hash.encode("utf-8"))
    if not ok:
        _failed[key] = attempts + [now]
        return None, tr("Неверный логин или пароль")
    if user.is_blocked:
        return None, tr("Аккаунт заблокирован администратором")
    _failed.pop(key, None)
    return user, None


def get_user(user_id):
    with get_session() as s:
        return s.get(User, user_id)


def update_profile(user_id, name, contact):
    name, contact = name.strip(), contact.strip()
    if len(name) < 2 or len(name) > 60:
        raise ValueError(tr("Имя: от 2 до 60 символов"))
    if not contact or len(contact) > 100:
        raise ValueError(tr("Укажите контакт (до 100 символов)"))
    with get_session() as s:
        user = s.get(User, user_id)
        user.name, user.contact = name, contact
        s.commit()
        return user


def change_password(user_id, old, new, new2):
    error = _check_password_rules(new, new2)
    if error:
        raise ValueError(error)
    with get_session() as s:
        user = s.get(User, user_id)
        if not bcrypt.checkpw(old.encode("utf-8"), user.password_hash.encode("utf-8")):
            raise ValueError(tr("Текущий пароль указан неверно"))
        user.password_hash = _hash(new)
        s.commit()


def set_avatar(user_id, src_path):
    new_path = image_service.save_image(src_path, "avatars", max_side=512)
    with get_session() as s:
        user = s.get(User, user_id)
        old = user.avatar_path
        user.avatar_path = new_path
        s.commit()
    image_service.delete_image(old)
    return get_user(user_id)
