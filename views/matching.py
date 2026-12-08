"""Smart Matching: возможные совпадения для всех ваших объявлений."""
import customtkinter as ctk

from components.empty_state import EmptyState
from components.match_card import MatchCard
from components.ui import card, label, page_header, primary_button
from services import matching_service
from views.base import ScrollPage
from services.i18n import tr


class MatchingView(ScrollPage):
    def __init__(self, master, app, **kw):
        super().__init__(master, app)
        page_header(self.body, "Smart Matching",
                    tr("Система сравнивает ваши объявления с чужими и показывает, насколько они похожи."))

        how = card(self.body)
        how.pack(fill="x", pady=(0, 20))
        label(how, tr("Как это работает"), 15, "bold").pack(anchor="w", padx=20, pady=(16, 4))
        w = matching_service.WEIGHTS
        label(how, tr("Сравниваются: название ({title}%), категория ({category}%), описание ({description}%), "
                      "корпус и место ({place}%), дата ({date}%). Это не искусственный интеллект, а понятное "
                      "сравнение признаков (RapidFuzz). Совпадение никогда не гарантировано — владельца нужно "
                      "подтвердить.", **w),
              13, color="text_soft", wraplength=760, justify="left").pack(anchor="w", padx=20, pady=(0, 16))

        results = matching_service.matches_for_user(app.user.id)
        if not results:
            EmptyState(self.body, "empty_no_matches", tr("Совпадений пока нет"),
                       tr("Создайте объявление — и мы будем искать похожие вещи среди чужих."),
                       action_text=tr("Создать объявление"),
                       action=lambda: app.navigate("add_item", kind="lost")).pack(pady=20)
            return
        for mine, other, score, reasons in results:
            MatchCard(self.body, mine, other, score, reasons,
                      lambda o: app.navigate("item_details", item_id=o.id)).pack(fill="x", pady=(0, 12))
