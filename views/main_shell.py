"""Главное окно после входа: боковая панель слева, страница справа.
Чтобы добавить страницу: создайте класс в views/ и впишите его в PAGES."""
import customtkinter as ctk

from components.sidebar import Sidebar
from components.ui import C
from views.add_item import AddItemView
from views.admin import AdminView
from views.chat import ChatView
from views.dashboard import DashboardView
from views.item_details import ItemDetailsView
from views.lost_found import LostFoundView
from views.matching import MatchingView
from views.notifications import NotificationsView
from views.profile import ProfileView

PAGES = {
    "dashboard": DashboardView,
    "lost_found": LostFoundView,
    "add_item": AddItemView,
    "item_details": ItemDetailsView,
    "matching": MatchingView,
    "chat": ChatView,
    "notifications": NotificationsView,
    "profile": ProfileView,
    "admin": AdminView,
}


class MainShell(ctk.CTkFrame):
    def __init__(self, master, app, start=None, history=None):
        super().__init__(master, fg_color=C["bg"], corner_radius=0)
        self.app = app
        self.page = None
        self.current = None      # (ключ, параметры) текущей страницы
        self.history = []        # для кнопки «Назад»
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(2, weight=1)

        self.sidebar = Sidebar(self, app)
        self.sidebar.grid(row=0, column=0, sticky="ns")
        ctk.CTkFrame(self, width=1, corner_radius=0, fg_color=C["border"]).grid(row=0, column=1, sticky="ns")
        self.content = ctk.CTkFrame(self, fg_color=C["bg"], corner_radius=0)
        self.content.grid(row=0, column=2, sticky="nsew")

        if start:   # пересборка окна (например, после смены языка): возвращаемся на ту же страницу
            self.history = list(history or [])
            self.current = start
            self._render_page(*start)
        else:
            self.navigate("dashboard", reset=True)

    def navigate(self, key, replace=False, reset=False, **kwargs):
        """replace=True — заменить текущую страницу в истории; reset=True — очистить историю."""
        if reset:
            self.history.clear()
        elif self.current and not replace:
            self.history.append(self.current)
        self.current = (key, kwargs)
        self._render_page(key, kwargs)

    def back(self):
        if self.history:
            self.current = self.history.pop()
            self._render_page(*self.current)
        else:
            self.navigate("dashboard", reset=True)

    def _render_page(self, key, kwargs):
        if self.page is not None:
            self.page.destroy()
            self.page = None
        for leftover in self.content.winfo_children():     # страховка от «призраков» прокручиваемых рамок
            leftover.destroy()
        cls = PAGES.get(key, DashboardView)
        self.page = cls(self.content, self.app, **kwargs)
        self.page.pack(fill="both", expand=True)
        self.sidebar.set_active(key)
