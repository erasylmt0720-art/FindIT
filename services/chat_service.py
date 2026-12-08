"""Внутренний чат. Доступ к диалогу есть только у двух его участников."""
from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import joinedload

from database.db import get_session
from database.models import Conversation, Item, Message, Notification, User
from services import image_service, notification_service, verification_service
from services.i18n import tr


def _member_check(s, conv, user_id):
    if conv is None or user_id not in (conv.user_a_id, conv.user_b_id):
        raise PermissionError(tr("Нет доступа к этому диалогу"))


def get_or_create_conversation(user_id, other_id, item_id=None):
    if user_id == other_id:
        raise ValueError(tr("Нельзя написать самому себе"))
    with get_session() as s:
        verification_service.require_verified(s, user_id)
        pair = or_(and_(Conversation.user_a_id == user_id, Conversation.user_b_id == other_id),
                   and_(Conversation.user_a_id == other_id, Conversation.user_b_id == user_id))
        stmt = select(Conversation).where(pair)
        stmt = stmt.where(Conversation.item_id == item_id) if item_id else stmt.where(Conversation.item_id.is_(None))
        conv = s.scalar(stmt)
        if conv is None:
            conv = Conversation(user_a_id=user_id, user_b_id=other_id, item_id=item_id)
            s.add(conv)
            s.commit()
        return conv.id


def get_conversation(conv_id, user_id):
    """Диалог с подгруженными участниками и объявлением."""
    with get_session() as s:
        conv = s.scalar(select(Conversation).options(
            joinedload(Conversation.user_a), joinedload(Conversation.user_b),
            joinedload(Conversation.item)).where(Conversation.id == conv_id))
        _member_check(s, conv, user_id)
        return conv


def partner_of(conv, user_id):
    return conv.user_b if conv.user_a_id == user_id else conv.user_a


def list_conversations(user_id):
    """[{'conv', 'partner', 'item', 'last', 'unread'}] — новые сверху."""
    rows = []
    with get_session() as s:
        convs = s.scalars(select(Conversation).options(
            joinedload(Conversation.user_a), joinedload(Conversation.user_b), joinedload(Conversation.item))
            .where(or_(Conversation.user_a_id == user_id, Conversation.user_b_id == user_id))).unique()
        for conv in convs:
            last = s.scalar(select(Message).where(Message.conversation_id == conv.id)
                            .order_by(Message.id.desc()).limit(1))
            if last is None:
                continue  # пустые диалоги не показываем
            unread = s.scalar(select(func.count(Message.id)).where(
                Message.conversation_id == conv.id, Message.sender_id != user_id,
                Message.is_read.is_(False))) or 0
            rows.append({"conv": conv, "partner": partner_of(conv, user_id), "item": conv.item,
                         "last": last, "unread": unread})
    rows.sort(key=lambda r: r["last"].id, reverse=True)
    return rows


def get_messages(conv_id, user_id, after_id=0):
    """Сообщения диалога (новее after_id). Чужие сообщения помечаются прочитанными."""
    with get_session() as s:
        conv = s.get(Conversation, conv_id)
        _member_check(s, conv, user_id)
        msgs = list(s.scalars(select(Message).where(Message.conversation_id == conv_id,
                                                    Message.id > after_id).order_by(Message.id)))
        if any(m.sender_id != user_id and not m.is_read for m in msgs):
            s.execute(update(Message).where(Message.conversation_id == conv_id,
                                            Message.sender_id != user_id).values(is_read=True))
            s.execute(update(Notification).where(Notification.user_id == user_id,
                                                 Notification.kind == "message",
                                                 Notification.conversation_id == conv_id).values(is_read=True))
            s.commit()
        return msgs


def send_message(conv_id, user_id, text="", image_src=None):
    text = (text or "").strip()
    if not text and not image_src:
        raise ValueError(tr("Введите сообщение"))
    if len(text) > 2000:
        raise ValueError(tr("Сообщение слишком длинное (максимум 2000 символов)"))
    with get_session() as s:
        verification_service.require_verified(s, user_id)
    image_path = image_service.save_image(image_src, "chat", max_side=1200) if image_src else None

    with get_session() as s:
        sender = s.get(User, user_id)
        if sender is None or sender.is_blocked:
            raise PermissionError(tr("Отправка сообщений недоступна"))
        conv = s.get(Conversation, conv_id)
        _member_check(s, conv, user_id)
        s.add(Message(conversation_id=conv_id, sender_id=user_id, text=text, image_path=image_path))
        recipient = conv.user_b_id if conv.user_a_id == user_id else conv.user_a_id
        preview = (text or notification_service.PHOTO)[:150]
        encoded = notification_service.encode("message", sender.name, preview)
        note = s.scalar(select(Notification).where(
            Notification.user_id == recipient, Notification.kind == "message",
            Notification.conversation_id == conv_id, Notification.is_read.is_(False)))
        if note:
            note.text = encoded
        else:
            s.add(Notification(user_id=recipient, kind="message", conversation_id=conv_id,
                               text=encoded))
        s.commit()


def unread_total(user_id):
    with get_session() as s:
        mine = select(Conversation.id).where(or_(Conversation.user_a_id == user_id,
                                                 Conversation.user_b_id == user_id))
        return s.scalar(select(func.count(Message.id)).where(
            Message.conversation_id.in_(mine), Message.sender_id != user_id,
            Message.is_read.is_(False))) or 0
