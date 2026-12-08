"""Уведомления: новые совпадения, сообщения, смена статуса."""
from sqlalchemy import func, select, update

from database.db import get_session
from database.models import Notification
from services import i18n


def create(user_id, kind, text, item_id=None, other_item_id=None, conversation_id=None):
    with get_session() as s:
        s.add(Notification(user_id=user_id, kind=kind, text=text[:250], item_id=item_id,
                           other_item_id=other_item_id, conversation_id=conversation_id))
        s.commit()


def list_for_user(user_id, limit=100):
    with get_session() as s:
        stmt = (select(Notification).where(Notification.user_id == user_id)
                .order_by(Notification.id.desc()).limit(limit))
        return list(s.scalars(stmt))


def unread_count(user_id):
    with get_session() as s:
        return s.scalar(select(func.count(Notification.id)).where(
            Notification.user_id == user_id, Notification.is_read.is_(False))) or 0


def mark_read(notification_id, user_id):
    with get_session() as s:
        s.execute(update(Notification).where(Notification.id == notification_id,
                                             Notification.user_id == user_id).values(is_read=True))
        s.commit()


def mark_all_read(user_id):
    with get_session() as s:
        s.execute(update(Notification).where(Notification.user_id == user_id).values(is_read=True))
        s.commit()


def latest_id(user_id):
    with get_session() as s:
        return s.scalar(select(func.max(Notification.id)).where(Notification.user_id == user_id)) or 0


def new_since(user_id, last_id):
    """Непрочитанные уведомления, появившиеся после last_id (для всплывающих подсказок)."""
    with get_session() as s:
        stmt = (select(Notification).where(Notification.user_id == user_id, Notification.id > last_id,
                                           Notification.is_read.is_(False))
                .order_by(Notification.id))
        return list(s.scalars(stmt))


# ---------- тексты уведомлений ----------
# В базе хранится не готовая фраза, а «шаблон + значения», поэтому при смене языка
# старые уведомления тоже показываются на новом языке.
SEP = "\x1f"
PHOTO = "\x00photo"
TEMPLATES = {
    "match": "Возможное совпадение {p0}%: «{p1}» ↔ «{p2}»",
    "status": "«{p0}»: статус изменён на «{p1}»",
    "claimed": "Кто-то верно ответил на контрольный вопрос по «{p0}». Статус: в процессе возврата",
    "message": "{p0}: {p1}",
    "verify_request": "{p0} отправил(а) студенческий билет на проверку",
    "verify_ok": "Ваш аккаунт подтверждён. Добро пожаловать в FindIt!",
}


def encode(key, *params):
    return ("@" + key + SEP + SEP.join(str(p).replace(SEP, " ") for p in params))[:250]


def render(n):
    """Текст уведомления на текущем языке."""
    text = n.text or ""
    if not text.startswith("@"):
        return text                      # старый формат: готовая фраза
    parts = text[1:].split(SEP)
    key, params = parts[0], parts[1:]
    template = TEMPLATES.get(key)
    if template is None:
        return " ".join(params)
    values = {f"p{i}": v for i, v in enumerate(params)}
    for i in range(3):
        values.setdefault(f"p{i}", "")
    if key == "status":
        values["p1"] = i18n.status_label(values["p1"])
    if key == "message" and values["p1"] == PHOTO:
        values["p1"] = i18n.tr("Фотография")
    return i18n.tr(template, **values)
