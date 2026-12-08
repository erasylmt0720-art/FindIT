"""Подтверждение аккаунта по фото студенческого билета.

Как это работает:
1. Студент после регистрации (или входа) загружает фото студенческого → статус «pending».
2. Администратор в Админ-панели → «Проверка студентов» смотрит фото и подтверждает или отклоняет.
3. Пока аккаунт не подтверждён, пользоваться приложением нельзя: ни искать, ни добавлять вещи,
   ни писать в чат. Это проверяется и в интерфейсе, и здесь, в сервисах (require_verified).
Администраторы считаются подтверждёнными всегда.
Фото студенческих лежат в uploads/student_cards и видны только администраторам.
"""
from datetime import datetime

from sqlalchemy import select

from database.db import get_session
from database.models import User
from services import image_service, notification_service
from services.i18n import tr

STATUSES = ("none", "pending", "approved", "rejected")


def is_verified(user):
    """True, если пользователь может пользоваться приложением."""
    return bool(user) and (user.role == "admin" or user.verification_status == "approved")


def require_verified(s, user_id):
    """Вызывается внутри сервисов перед действием. Бросает PermissionError, если аккаунт не подтверждён."""
    user = s.get(User, user_id)
    if user is None or user.is_blocked:
        raise PermissionError(tr("Аккаунт недоступен"))
    if not is_verified(user):
        raise PermissionError(tr("Сначала подтвердите аккаунт фото студенческого билета"))
    return user


def status_label(status):
    return tr({"none": "Не подтверждён", "pending": "На проверке", "approved": "Подтверждён",
               "rejected": "Отклонён"}.get(status, status))


# ---------------------------------------------------------------- студент
def submit_card(user_id, src_path):
    """Сохранить фото студенческого и отправить на проверку. Возвращает обновлённого пользователя."""
    if not src_path:
        raise ValueError(tr("Выберите фото студенческого билета"))
    new_path = image_service.save_image(src_path, "student_cards", max_side=1600)
    with get_session() as s:
        user = s.get(User, user_id)
        if user is None:
            image_service.delete_image(new_path)
            raise ValueError(tr("Пользователь не найден"))
        if user.verification_status == "approved":
            image_service.delete_image(new_path)
            return user
        old = user.student_card_path
        user.student_card_path = new_path
        user.verification_status = "pending"
        user.verification_note = ""
        user.card_submitted_at = datetime.now()
        name = user.name
        s.commit()
        admins = list(s.scalars(select(User.id).where(User.role == "admin", User.is_blocked.is_(False))))
    image_service.delete_image(old)
    for admin_id in admins:
        notification_service.create(admin_id, "verify", notification_service.encode("verify_request", name))
    with get_session() as s:
        return s.get(User, user_id)


# ---------------------------------------------------------------- администратор
def _require_admin(s, actor_id):
    user = s.get(User, actor_id)
    if not user or user.role != "admin" or user.is_blocked:
        raise PermissionError(tr("Недостаточно прав"))


def list_pending(actor_id):
    with get_session() as s:
        _require_admin(s, actor_id)
        stmt = (select(User).where(User.verification_status == "pending", User.role != "admin")
                .order_by(User.card_submitted_at))
        return list(s.scalars(stmt))


def pending_count():
    with get_session() as s:
        return len(list(s.scalars(select(User.id).where(User.verification_status == "pending",
                                                          User.role != "admin"))))


def approve(actor_id, user_id):
    with get_session() as s:
        _require_admin(s, actor_id)
        user = s.get(User, user_id)
        if user is None:
            raise ValueError(tr("Пользователь не найден"))
        user.verification_status = "approved"
        user.verification_note = ""
        user.verified_at = datetime.now()
        s.commit()
    notification_service.create(user_id, "verify", notification_service.encode("verify_ok"))


def reject(actor_id, user_id, reason=""):
    reason = (reason or "").strip()[:250]
    with get_session() as s:
        _require_admin(s, actor_id)
        user = s.get(User, user_id)
        if user is None:
            raise ValueError(tr("Пользователь не найден"))
        if user.role == "admin":
            raise ValueError(tr("Администратора нельзя лишить подтверждения"))
        user.verification_status = "rejected"
        user.verification_note = reason
        user.verified_at = None
        s.commit()
