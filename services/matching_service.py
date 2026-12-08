"""Smart Matching: сравнение потерянных и найденных вещей.

Это НЕ искусственный интеллект, а понятная взвешенная оценка признаков:
    название   35%   (RapidFuzz: насколько похожи слова)
    категория  25%   (одна категория = полный балл)
    описание   15%   (RapidFuzz)
    место      15%   (тот же корпус + похожее место)
    дата       10%   (чем ближе даты, тем выше)
Если категории разные — итог снижается. Результат — «возможное совпадение», не гарантия.
Веса можно менять в словаре WEIGHTS."""
from rapidfuzz import fuzz
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from database.db import get_session
from database.models import Item, Notification
from services import catalog_service, notification_service
from services.i18n import tr

WEIGHTS = {"title": 35, "category": 25, "description": 15, "place": 15, "date": 10}
THRESHOLD = 40          # ниже этого процента совпадения не показываем
NOTIFY_THRESHOLD = 55   # с этого процента отправляем уведомление
OPTS = (joinedload(Item.author), joinedload(Item.category))


def level(score):
    return tr("Высокое сходство") if score >= 75 else tr("Среднее сходство") if score >= 55 else tr("Низкое сходство")


def _norm(text):
    return " ".join((text or "").casefold().split())


def score_pair(a, b):
    """Возвращает (процент 0–100, [причины]) для пары объявлений."""
    reasons = []

    title_s = fuzz.token_set_ratio(_norm(a.title), _norm(b.title)) / 100
    if title_s >= 0.6:
        reasons.append(tr("Названия похожи ({p}%)", p=round(title_s * 100)))

    same_cat = a.category_id is not None and a.category_id == b.category_id
    either_other = any(i.category and i.category.code == "other" for i in (a, b))
    cat_s = 1.0 if same_cat else 0.3 if either_other else 0.0
    if same_cat and a.category:
        reasons.append(tr("Одна категория: {name}",
                           name=catalog_service.category_label(a.category.code, a.category.name)))

    da, db_ = _norm(a.description), _norm(b.description)
    if da and db_:
        desc_s = fuzz.token_set_ratio(da, db_) / 100
        if desc_s >= 0.5:
            reasons.append(tr("В описаниях есть общие признаки"))
    else:
        desc_s = 0.3

    place_text = fuzz.token_set_ratio(_norm(a.place), _norm(b.place)) / 100 if a.place and b.place else 0
    same_building = bool(a.building_id) and a.building_id == b.building_id
    place_s = min(1.0, (0.7 if same_building else 0.0) + 0.3 * place_text)
    if same_building:
        reasons.append(tr("Один корпус: {name}", name=catalog_service.get_building_name(a.building_id)))
    if place_text >= 0.6:
        reasons.append(tr("Похожее место"))

    gap = abs((a.event_date - b.event_date).days)
    date_s = max(0.0, 1 - gap / 14)
    lost, found = (a, b) if a.kind == "lost" else (b, a)
    if found.event_date < lost.event_date:       # найдено раньше, чем потеряно — маловероятно
        date_s *= 0.4
    elif gap <= 2:
        reasons.append(tr("Даты близки") if gap else tr("Одна и та же дата"))

    total = (WEIGHTS["title"] * title_s + WEIGHTS["category"] * cat_s + WEIGHTS["description"] * desc_s
             + WEIGHTS["place"] * place_s + WEIGHTS["date"] * date_s)
    if cat_s == 0:
        total *= 0.6
    return round(total), reasons


def _candidates(s, item):
    opposite = "found" if item.kind == "lost" else "lost"
    stmt = (select(Item).options(*OPTS)
            .where(Item.kind == opposite, Item.status != "returned", Item.user_id != item.user_id))
    return list(s.scalars(stmt))


def matches_for_item(item_id, limit=5):
    """[(другое объявление, процент, причины)] по убыванию сходства."""
    with get_session() as s:
        item = s.scalar(select(Item).options(*OPTS).where(Item.id == item_id))
        if not item:
            return []
        result = []
        for other in _candidates(s, item):
            score, reasons = score_pair(item, other)
            if score >= THRESHOLD:
                result.append((other, score, reasons))
    result.sort(key=lambda r: r[1], reverse=True)
    return result[:limit]


def matches_for_user(user_id, limit=30):
    """[(моё объявление, чужое, процент, причины)] для всех активных объявлений пользователя."""
    with get_session() as s:
        mine = list(s.scalars(select(Item).options(*OPTS)
                              .where(Item.user_id == user_id, Item.status != "returned")))
        result = []
        for item in mine:
            for other in _candidates(s, item):
                score, reasons = score_pair(item, other)
                if score >= THRESHOLD:
                    result.append((item, other, score, reasons))
    result.sort(key=lambda r: r[2], reverse=True)
    return result[:limit]


def notify_new_item(item_id):
    """После публикации: уведомить авторов о сильных совпадениях (без дублей)."""
    with get_session() as s:
        item = s.scalar(select(Item).options(*OPTS).where(Item.id == item_id))
        if not item:
            return
        for other in _candidates(s, item):
            score, _ = score_pair(item, other)
            if score < NOTIFY_THRESHOLD:
                continue
            for owner_id, mine, theirs in ((item.user_id, item, other), (other.user_id, other, item)):
                exists = s.scalar(select(Notification.id).where(
                    Notification.user_id == owner_id, Notification.kind == "match",
                    Notification.item_id == mine.id, Notification.other_item_id == theirs.id))
                if exists:
                    continue
                s.add(Notification(
                    user_id=owner_id, kind="match", item_id=mine.id, other_item_id=theirs.id,
                    text=notification_service.encode("match", score, mine.title, theirs.title)))
        s.commit()
