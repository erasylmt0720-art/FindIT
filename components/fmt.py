"""Форматирование дат для интерфейса."""
from datetime import datetime

from services.i18n import tr


def fmt_dt(dt):
    if dt.date() == datetime.now().date():
        return tr("сегодня") + " " + dt.strftime("%H:%M")
    return dt.strftime("%d.%m.%Y %H:%M")
