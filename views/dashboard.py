"""Главная панель: баннер, статистика, последние объявления, совпадения."""
import customtkinter as ctk

from components.anim import count_up
from components.cards import CardGrid
from components.empty_state import EmptyState
from components.hero import Hero
from components.images import get_icon
from components.ui import C, bind_click, card, label, link_button
from services import item_service, matching_service
from views.base import ScrollPage
from services.i18n import tr


class DashboardView(ScrollPage):
    def __init__(self, master, app, **kw):
        super().__init__(master, app)
        Hero(self.body, app).pack(fill="x")
        self._stats(self.body)

        columns = ctk.CTkFrame(self.body, fg_color="transparent")
        columns.pack(fill="x", pady=(28, 0))
        columns.grid_columnconfigure(0, weight=1)
        self._recent(columns).grid(row=0, column=0, sticky="nsew", padx=(0, 24))
        self._matches(columns).grid(row=0, column=1, sticky="n")

    # ----- статистика -----
    def _stats(self, parent):
        stats = item_service.get_stats()
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=(24, 0))
        data = [(tr("Потеряно"), stats["lost"], "search", "lost_bg", "lost_fg"),
                (tr("Найдено"), stats["found"], "pin", "found_bg", "found_fg"),
                (tr("Возвращено"), stats["returned"], "sparkles", "accent_soft", "accent_text")]
        for i, (title, value, icon, bg, fg) in enumerate(data):
            row.grid_columnconfigure(i, weight=1, uniform="stat")
            box = card(row)
            box.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0 if i == 2 else 8))
            ctk.CTkLabel(box, text="", width=48, height=48, corner_radius=14, fg_color=C[bg],
                         image=get_icon(icon, C[fg], 22)).pack(side="left", padx=(18, 14), pady=18)
            texts = ctk.CTkFrame(box, fg_color="transparent")
            texts.pack(side="left")
            label(texts, title, 13, color="muted").pack(anchor="w")
            number = label(texts, "0", 30, "bold")
            number.pack(anchor="w")
            count_up(number, value)

    # ----- последние объявления -----
    def _recent(self, parent):
        box = ctk.CTkFrame(parent, fg_color="transparent")
        head = ctk.CTkFrame(box, fg_color="transparent")
        head.pack(fill="x", pady=(0, 14))
        label(head, tr("Последние объявления"), 16, "bold").pack(side="left")
        link_button(head, tr("Все объявления →"), lambda: self.app.navigate("lost_found")).pack(side="right")

        items = item_service.recent_items(6)
        if items:
            CardGrid(box, items, lambda it: self.app.navigate("item_details", item_id=it.id)).pack(fill="x")
        else:
            EmptyState(box, "empty_no_items", tr("Объявлений пока нет"),
                       tr("Потеряли что-то или нашли чужую вещь? Создайте первое объявление."),
                       action_text=tr("Создать объявление"),
                       action=lambda: self.app.navigate("add_item", kind="lost")).pack(pady=20)
        return box

    # ----- возможные совпадения -----
    def _matches(self, parent):
        box = card(parent, width=320)
        head = ctk.CTkFrame(box, fg_color="transparent")
        head.pack(fill="x", padx=20, pady=(18, 6))
        label(head, tr("Возможные совпадения"), 16, "bold").pack(side="left")
        link_button(head, tr("Все →"), lambda: self.app.navigate("matching")).pack(side="right")

        found = matching_service.matches_for_user(self.app.user.id, limit=3)
        if not found:
            EmptyState(box, "empty_no_matches", tr("Совпадений пока нет"),
                       tr("Когда система найдёт похожие объявления, они появятся здесь."),
                       compact=True).pack(padx=16, pady=(4, 12))
            return box
        for mine, other, score, _reasons in found:
            row = ctk.CTkFrame(box, corner_radius=12, fg_color=C["surface_alt"])
            row.pack(fill="x", padx=16, pady=(0, 10))
            label(row, f"{score}%", 20, "bold", "accent_text").pack(side="right", padx=14, pady=10)
            label(row, f"{mine.title}\n↔ {other.title}", 13, wraplength=190, justify="left", anchor="w"
                  ).pack(side="left", padx=14, pady=10)
            bind_click(row, lambda o=other: self.app.navigate("item_details", item_id=o.id))
        ctk.CTkFrame(box, fg_color="transparent", height=6).pack()
        return box
