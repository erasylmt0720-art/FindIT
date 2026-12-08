"""Функции администратора. Каждая функция сама проверяет, что actor_id — админ."""
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from database.db import get_session
from database.models import Category, Item, Report, User
from services import catalog_service, item_service
from services.i18n import tr


def _require_admin(s, actor_id):
    user = s.get(User, actor_id)
    if not user or user.role != "admin" or user.is_blocked:
        raise PermissionError(tr("Недостаточно прав"))


def overview(actor_id):
    with get_session() as s:
        _require_admin(s, actor_id)

        def count(model, *cond):
            return s.scalar(select(func.count(model.id)).where(*cond)) or 0
        return {"users": count(User), "items": count(Item),
                "active": count(Item, Item.status != "returned"),
                "returned": count(Item, Item.status == "returned"),
                "reports": count(Report, Report.status == "open")}


def chart_data(actor_id):
    """Данные для графиков: где чаще теряют, какие вещи, динамика за 14 дней."""
    with get_session() as s:
        _require_admin(s, actor_id)
        items = list(s.scalars(select(Item).options(joinedload(Item.category))))
    by_building, by_category = {}, {}
    for it in items:
        if it.kind == "lost":
            name = catalog_service.get_building_name(it.building_id)
            by_building[name] = by_building.get(name, 0) + 1
        cat = catalog_service.category_label(it.category.code, it.category.name) if it.category else tr("Без категории")
        by_category[cat] = by_category.get(cat, 0) + 1
    days = [date.today() - timedelta(days=i) for i in range(13, -1, -1)]
    lost = [sum(1 for i in items if i.kind == "lost" and i.event_date == d) for d in days]
    found = [sum(1 for i in items if i.kind == "found" and i.event_date == d) for d in days]
    return {"by_building": by_building, "by_category": by_category,
            "labels": [d.strftime("%d.%m") for d in days], "lost": lost, "found": found}


# ---------- пользователи ----------
def list_users(actor_id):
    with get_session() as s:
        _require_admin(s, actor_id)
        rows = []
        for u in s.scalars(select(User).order_by(User.id)):
            n = s.scalar(select(func.count(Item.id)).where(Item.user_id == u.id)) or 0
            rows.append((u, n))
        return rows


def set_blocked(actor_id, target_id, blocked):
    with get_session() as s:
        _require_admin(s, actor_id)
        if target_id == actor_id:
            raise ValueError(tr("Нельзя заблокировать самого себя"))
        s.get(User, target_id).is_blocked = bool(blocked)
        s.commit()


def set_role(actor_id, target_id, role):
    with get_session() as s:
        _require_admin(s, actor_id)
        if target_id == actor_id:
            raise ValueError(tr("Нельзя менять собственную роль"))
        target = s.get(User, target_id)
        target.role = "admin" if role == "admin" else "user"
        if target.role == "admin":                 # администратор всегда считается подтверждённым
            target.verification_status = "approved"
        s.commit()


def delete_user_items(actor_id, target_id):
    """Удалить все объявления пользователя (спам). Возвращает количество."""
    with get_session() as s:
        _require_admin(s, actor_id)
        ids = list(s.scalars(select(Item.id).where(Item.user_id == target_id)))
    for item_id in ids:
        item_service.delete_item(actor_id, item_id)
    return len(ids)


# ---------- жалобы ----------
def list_reports(actor_id, status="open"):
    with get_session() as s:
        _require_admin(s, actor_id)
        stmt = (select(Report).options(joinedload(Report.reporter), joinedload(Report.item))
                .where(Report.status == status).order_by(Report.id.desc()))
        return list(s.scalars(stmt))


def close_report(actor_id, report_id):
    with get_session() as s:
        _require_admin(s, actor_id)
        report = s.get(Report, report_id)
        if report:
            report.status = "closed"
            s.commit()


# ---------- категории ----------
def list_categories(actor_id):
    with get_session() as s:
        _require_admin(s, actor_id)
        rows = []
        for c in s.scalars(select(Category).order_by(Category.id)):
            n = s.scalar(select(func.count(Item.id)).where(Item.category_id == c.id)) or 0
            rows.append((c, n))
        return rows


def add_category(actor_id, name):
    name = name.strip()
    if not (2 <= len(name) <= 40):
        raise ValueError(tr("Название категории: от 2 до 40 символов"))
    with get_session() as s:
        _require_admin(s, actor_id)
    catalog_service.add_category(name)


def rename_category(actor_id, code, name):
    name = name.strip()
    if not (2 <= len(name) <= 40):
        raise ValueError(tr("Название категории: от 2 до 40 символов"))
    with get_session() as s:
        _require_admin(s, actor_id)
    catalog_service.rename_category(code, name)


def delete_category(actor_id, code):
    with get_session() as s:
        _require_admin(s, actor_id)
        cat = s.scalar(select(Category).where(Category.code == code))
        used = s.scalar(select(func.count(Item.id)).where(Item.category_id == cat.id)) if cat else 0
        if used:
            raise ValueError(tr("Нельзя удалить категорию, в которой есть объявления"))
        if code == "other":
            raise ValueError(tr("Категорию «Другое» удалить нельзя"))
    catalog_service.remove_category(code)
