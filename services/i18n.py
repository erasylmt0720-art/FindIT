"""Язык интерфейса: русский (ru) и қазақша (kk).

Как это работает: в коде текст пишется по-русски внутри tr("..."),
а казахский вариант лежит в словаре services/lang_kk.py (русский текст -> казахский).
Нет перевода в словаре — показывается русский текст, ничего не ломается.
tr("Привет, {name}", name="Анна") — подстановка значений тоже работает.
"""
from services.lang_kk import KK

LANGS = {"ru": "RU", "kk": "ҚАЗ"}
_lang = "ru"


def get_lang():
    return _lang


def set_lang(code):
    global _lang
    _lang = code if code in LANGS else "ru"


def tr(source, /, **params):
    """source — русский текст из кода; params — значения для {подстановок} (любые имена, даже text)."""
    s = KK.get(source, source) if _lang == "kk" else source
    if params:
        try:
            s = s.format(**params)
        except (KeyError, IndexError, ValueError):
            pass
    return s


# ---------- статусы и типы объявлений ----------
STATUS_ORDER = ("active", "in_progress", "returned")
_STATUS_RU = {"active": "Активно", "in_progress": "В процессе возврата", "returned": "Возвращено"}
_KIND_RU = {"lost": "Потеряно", "found": "Найдено"}


def kind_label(kind):
    return tr(_KIND_RU.get(kind, kind))


def status_label(status):
    return tr(_STATUS_RU.get(status, status))


def status_options():
    """[(код, подпись)] в нужном порядке."""
    return [(code, status_label(code)) for code in STATUS_ORDER]


# ---------- месяцы (для дат) ----------
MONTHS = {
    "ru": ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа",
           "сентября", "октября", "ноября", "декабря"],
    "kk": ["қаңтар", "ақпан", "наурыз", "сәуір", "мамыр", "маусым", "шілде", "тамыз",
           "қыркүйек", "қазан", "қараша", "желтоқсан"],
}


def month_name(month):
    return MONTHS[_lang][month - 1]
