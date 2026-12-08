"""Объявления: создание, правка, удаление, поиск, избранное, жалобы, проверка владельца.
Права проверяются ЗДЕСЬ (а не только в интерфейсе): менять/удалять чужое объявление нельзя."""
import hashlib
from datetime import date, datetime, timedelta

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.orm import joinedload

from database.db import get_session
from database.models import (Category, Conversation, Favorite, Item, Notification,
                             Report, User)
from services import catalog_service, image_service, notification_service, verification_service
from services.i18n import tr

OPTS = (joinedload(Item.author), joinedload(Item.category))
STATUSES = ("active", "in_progress", "returned")


# ---------------------------------------------------------------- вспомогательное
def _is_admin(s, user_id):
    user = s.get(User, user_id)
    return bool(user and user.role == "admin" and not user.is_blocked)


def _check_can_edit(s, item, actor_id):
    if item is None:
        raise ValueError(tr("Объявление не найдено"))
    if item.user_id != actor_id and not _is_admin(s, actor_id):
        raise PermissionError(tr("Нет прав на изменение этого объявления"))


def _hash_answer(text):
    return hashlib.sha256(" ".join((text or "").casefold().split()).encode("utf-8")).hexdigest()


def _validate(kind, title, description, place, extra, event_date, building_id, question):
    if kind not in ("lost", "found"):
        raise ValueError(tr("Выберите, потеряли вы вещь или нашли"))
    title = title.strip()
    if len(title) < 2 or len(title) > 120:
        raise ValueError(tr("Название: от 2 до 120 символов"))
    if len(description.strip()) > 1000 or len(extra.strip()) > 1000:
        raise ValueError(tr("Описание слишком длинное (максимум 1000 символов)"))
    if len(place.strip()) > 120:
        raise ValueError(tr("Место: не длиннее 120 символов"))
    if not isinstance(event_date, date):
        raise ValueError(tr("Укажите дату"))
    if event_date > date.today():
        raise ValueError(tr("Дата не может быть в будущем"))
    if event_date < date.today() - timedelta(days=365):
        raise ValueError(tr("Дата слишком старая (больше года назад)"))
    if not building_id:
        raise ValueError(tr("Выберите корпус"))
    if building_id not in {b.get("id") for b in catalog_service.get_buildings()}:
        raise ValueError(tr("Выбран неизвестный корпус"))
    if len(question.strip()) > 200:
        raise ValueError(tr("Контрольный вопрос слишком длинный"))


# ---------------------------------------------------------------- создание / правка
def create_item(user_id, kind, title, category_code="other", description="", event_date=None,
                building_id=None, place="", extra="", photo_src=None,
                control_question="", control_answer=""):
    with get_session() as s:
        verification_service.require_verified(s, user_id)
    event_date = event_date or date.today()
    _validate(kind, title, description, place, extra, event_date, building_id, control_question)
    if control_question.strip() and not control_answer.strip():
        raise ValueError(tr("Укажите ответ на контрольный вопрос"))
    photo_path = image_service.save_image(photo_src, "items") if photo_src else None

    with get_session() as s:
        category = s.scalar(select(Category).where(Category.code == category_code))
        item = Item(
            user_id=user_id, kind=kind, title=title.strip(), description=description.strip(),
            event_date=event_date, building_id=building_id or None, place=place.strip(),
            extra=extra.strip(), photo_path=photo_path,
            control_question=control_question.strip() if kind == "found" else "",
            control_answer_hash=_hash_answer(control_answer) if kind == "found" and control_question.strip() else "",
            category_id=category.id if category else None)
        s.add(item)
        s.commit()
        item_id = item.id

    from services import matching_service
    matching_service.notify_new_item(item_id)
    return item_id


def update_item(actor_id, item_id, title, category_code, description, event_date, building_id,
                place, extra, photo_src=None, control_question="", control_answer=""):
    with get_session() as s:
        item = s.get(Item, item_id)
        _check_can_edit(s, item, actor_id)
        verification_service.require_verified(s, actor_id)
        _validate(item.kind, title, description, place, extra, event_date, building_id, control_question)
        old_photo = item.photo_path
        if photo_src:
            item.photo_path = image_service.save_image(photo_src, "items")
        category = s.scalar(select(Category).where(Category.code == category_code))
        item.title, item.description = title.strip(), description.strip()
        item.event_date, item.building_id = event_date, building_id or None
        item.place, item.extra = place.strip(), extra.strip()
        item.category_id = category.id if category else None
        if item.kind == "found":
            item.control_question = control_question.strip()
            if not control_question.strip():
                item.control_answer_hash = ""
            elif control_answer.strip():
                item.control_answer_hash = _hash_answer(control_answer)
            elif not item.control_answer_hash:
                raise ValueError(tr("Укажите ответ на контрольный вопрос"))
        s.commit()
    if photo_src:
        image_service.delete_image(old_photo)


def delete_item(actor_id, item_id):
    with get_session() as s:
        item = s.get(Item, item_id)
        _check_can_edit(s, item, actor_id)
        photo = item.photo_path
        s.execute(delete(Favorite).where(Favorite.item_id == item_id))
        s.execute(delete(Report).where(Report.item_id == item_id))
        s.execute(delete(Notification).where(or_(Notification.item_id == item_id,
                                                 Notification.other_item_id == item_id)))
        s.execute(update(Conversation).where(Conversation.item_id == item_id).values(item_id=None))
        s.delete(item)
        s.commit()
    image_service.delete_image(photo)


def set_status(actor_id, item_id, status):
    """Смена статуса. Заинтересованные пользователи получают уведомление."""
    if status not in STATUSES:
        raise ValueError(tr("Неизвестный статус"))
    with get_session() as s:
        item = s.get(Item, item_id)
        _check_can_edit(s, item, actor_id)
        if item.status == status:
            return
        item.status = status
        item.returned_at = datetime.now() if status == "returned" else None
        title = item.title
        watchers = set(s.scalars(select(Favorite.user_id).where(Favorite.item_id == item_id)))
        for conv in s.scalars(select(Conversation).where(Conversation.item_id == item_id)):
            watchers.update((conv.user_a_id, conv.user_b_id))
        watchers.discard(actor_id)
        s.commit()
    for uid in watchers:
        notification_service.create(uid, "status", notification_service.encode("status", title, status),
                                    item_id=item_id)


# ---------------------------------------------------------------- чтение
def get_item(item_id):
    with get_session() as s:
        return s.scalar(select(Item).options(*OPTS).where(Item.id == item_id))


def search_items(text="", kind=None, category_code=None, building_id=None, days=None,
                 status="active", user_id=None, limit=300):
    """status: 'active' (не возвращённые) / 'returned' / 'all'."""
    stmt = select(Item).options(*OPTS)
    if kind in ("lost", "found"):
        stmt = stmt.where(Item.kind == kind)
    if category_code:
        stmt = stmt.join(Category, Item.category_id == Category.id).where(Category.code == category_code)
    if building_id:
        stmt = stmt.where(Item.building_id == building_id)
    if days is not None:
        stmt = stmt.where(Item.event_date >= date.today() - timedelta(days=days))
    if status == "active":
        stmt = stmt.where(Item.status != "returned")
    elif status == "returned":
        stmt = stmt.where(Item.status == "returned")
    if user_id:
        stmt = stmt.where(Item.user_id == user_id)
    stmt = stmt.order_by(Item.created_at.desc(), Item.id.desc()).limit(limit)
    with get_session() as s:
        items = list(s.scalars(stmt))
    needle = " ".join(text.casefold().split())
    if needle:
        def hit(i):
            hay = " ".join([i.title, i.description, i.place,
                            catalog_service.category_label(i.category.code, i.category.name) if i.category else "",
                            i.category.name if i.category else ""]).casefold()
            return all(word in hay for word in needle.split())
        items = [i for i in items if hit(i)]
    return items


def recent_items(limit=6):
    return search_items(limit=limit)[:limit]


def user_items(user_id):
    return search_items(status="all", user_id=user_id)


def returned_history(user_id):
    """Возвращённые вещи, где пользователь — автор или участник переписки по объявлению."""
    with get_session() as s:
        convo_items = select(Conversation.item_id).where(
            or_(Conversation.user_a_id == user_id, Conversation.user_b_id == user_id),
            Conversation.item_id.is_not(None))
        stmt = (select(Item).options(*OPTS)
                .where(Item.status == "returned", or_(Item.user_id == user_id, Item.id.in_(convo_items)))
                .order_by(Item.returned_at.desc()))
        return list(s.scalars(stmt))


def get_stats():
    """Числа для карточек на Dashboard."""
    with get_session() as s:
        def count(*cond):
            return s.scalar(select(func.count(Item.id)).where(*cond)) or 0
        return {"lost": count(Item.kind == "lost", Item.status != "returned"),
                "found": count(Item.kind == "found", Item.status != "returned"),
                "returned": count(Item.status == "returned")}


# ---------------------------------------------------------------- избранное
def is_favorite(user_id, item_id):
    with get_session() as s:
        return s.scalar(select(Favorite.id).where(Favorite.user_id == user_id,
                                                  Favorite.item_id == item_id)) is not None


def toggle_favorite(user_id, item_id):
    """Возвращает True, если объявление теперь в избранном."""
    with get_session() as s:
        verification_service.require_verified(s, user_id)
        fav = s.scalar(select(Favorite).where(Favorite.user_id == user_id, Favorite.item_id == item_id))
        if fav:
            s.delete(fav)
            s.commit()
            return False
        s.add(Favorite(user_id=user_id, item_id=item_id))
        s.commit()
        return True


def favorite_items(user_id):
    with get_session() as s:
        stmt = (select(Item).options(*OPTS).join(Favorite, Favorite.item_id == Item.id)
                .where(Favorite.user_id == user_id).order_by(Favorite.id.desc()))
        return list(s.scalars(stmt))


# ---------------------------------------------------------------- жалобы
def report_item(reporter_id, item_id, reason):
    reason = reason.strip()
    if len(reason) < 3 or len(reason) > 500:
        raise ValueError(tr("Опишите причину жалобы (от 3 до 500 символов)"))
    with get_session() as s:
        verification_service.require_verified(s, reporter_id)
        item = s.get(Item, item_id)
        if item is None:
            raise ValueError(tr("Объявление не найдено"))
        if item.user_id == reporter_id:
            raise ValueError(tr("Нельзя пожаловаться на своё объявление"))
        if s.scalar(select(Report.id).where(Report.reporter_id == reporter_id, Report.item_id == item_id,
                                            Report.status == "open")):
            raise ValueError(tr("Вы уже отправили жалобу на это объявление"))
        s.add(Report(reporter_id=reporter_id, item_id=item_id, reason=reason))
        s.commit()


# ---------------------------------------------------------------- проверка владельца
def verify_owner(user_id, item_id, answer):
    """Проверка по контрольному вопросу. При успехе уведомляем нашедшего."""
    with get_session() as s:
        verification_service.require_verified(s, user_id)
        item = s.get(Item, item_id)
        if item is None or item.kind != "found" or not item.control_answer_hash:
            raise ValueError(tr("У этого объявления нет контрольного вопроса"))
        if item.user_id == user_id:
            raise ValueError(tr("Это ваше объявление"))
        ok = _hash_answer(answer) == item.control_answer_hash
        finder_id, title = item.user_id, item.title
        if ok:
            item.status = "in_progress"
        s.commit()
    if ok:
        notification_service.create(finder_id, "status", notification_service.encode("claimed", title),
                                    item_id=item_id)
    return ok
