"""Лента объявлений: переключатель Потеряно/Найдено, поиск, фильтры."""
import customtkinter as ctk

from components.cards import CardGrid
from components.empty_state import EmptyState
from components.tabs import Tabs
from components.ui import card, label, option_menu, page_header, primary_button, text_entry
from services import catalog_service, item_service
from views.base import ScrollPage
from services.i18n import tr


class LostFoundView(ScrollPage):
    def __init__(self, master, app, kind=None, **kw):
        super().__init__(master, app)
        self._job = None
        self.buildings = {catalog_service.building_label(b): b["id"] for b in catalog_service.get_buildings()}
        # подписи -> значения (собираются при открытии страницы, поэтому зависят от языка)
        self.date_opts = {tr("Любая дата"): None, tr("Сегодня"): 0, tr("7 дней"): 7, tr("30 дней"): 30}
        self.status_opts = {tr("Активные"): "active", tr("Возвращённые"): "returned", tr("Все"): "all"}

        _, right = page_header(self.body, "Lost & Found", tr("Все объявления университета"))
        primary_button(right, tr("Создать объявление"), lambda: app.navigate("add_item", kind="lost"),
                       icon="plus").pack()

        bar = card(self.body)
        bar.pack(fill="x")
        row1 = ctk.CTkFrame(bar, fg_color="transparent")
        row1.pack(fill="x", padx=16, pady=(16, 8))
        self.tabs = Tabs(row1, [("all", tr("Все")), ("lost", tr("Потеряно")), ("found", tr("Найдено"))],
                         lambda v: self._reload(), initial=kind if kind in ("lost", "found") else "all")
        self.tabs.pack(side="left")
        self.search = text_entry(row1, tr("Поиск: название, описание, место"), width=320)
        self.search.pack(side="right")
        self.search.bind("<KeyRelease>", lambda e: self._debounce())

        row2 = ctk.CTkFrame(bar, fg_color="transparent")
        row2.pack(fill="x", padx=16, pady=(0, 16))
        self.cat_var = ctk.StringVar(value=tr("Все категории"))
        self.bld_var = ctk.StringVar(value=tr("Все корпуса"))
        self.date_var = ctk.StringVar(value=tr("Любая дата"))
        self.status_var = ctk.StringVar(value=tr("Активные"))
        for values, var, width in (
                ([tr("Все категории")] + catalog_service.category_names(), self.cat_var, 190),
                ([tr("Все корпуса")] + list(self.buildings), self.bld_var, 190),
                (list(self.date_opts), self.date_var, 140),
                (list(self.status_opts), self.status_var, 150)):
            option_menu(row2, values, variable=var, command=lambda v: self._reload(), width=width
                        ).pack(side="left", padx=(0, 10))

        self.count = label(self.body, "", 13, color="muted")
        self.count.pack(anchor="w", pady=(18, 10))
        self.results = ctk.CTkFrame(self.body, fg_color="transparent")
        self.results.pack(fill="x")
        self._reload()

    def _debounce(self):
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(300, self._reload)

    def _reload(self):
        self._job = None
        kind = None if self.tabs.value == "all" else self.tabs.value
        cat = catalog_service.code_by_name(self.cat_var.get())
        items = item_service.search_items(
            self.search.get(), kind, cat, self.buildings.get(self.bld_var.get()),
            self.date_opts[self.date_var.get()], self.status_opts[self.status_var.get()])
        for w in self.results.winfo_children():
            w.destroy()
        self.count.configure(text=tr("Найдено объявлений: {n}", n=len(items)))
        if items:
            CardGrid(self.results, items, lambda it: self.app.navigate("item_details", item_id=it.id)
                     ).pack(fill="x")
        else:
            EmptyState(self.results, "empty_no_results", tr("Ничего не найдено"),
                       tr("Попробуйте изменить запрос или фильтры.")).pack(pady=30)
