"""Боковая панель навигации.
Новый пункт меню = одна строка в списке NAV_ITEMS (+ страница в views/main_shell.py)."""
import customtkinter as ctk

from components import art
from components.images import get_icon
from components.ui import C, font, label, logo
from services import i18n
from services.i18n import tr

NAV_ITEMS = [
    ("dashboard", "home", "Главная"),
    ("lost_found", "list", "Lost & Found"),
    ("matching", "sparkles", "Smart Matching"),
    ("chat", "chat", "Чат"),
    ("notifications", "bell", "Уведомления"),
    ("profile", "user", "Профиль"),
]
ADMIN_ITEM = ("admin", "shield", "Админ-панель")
# какие пункты подсвечивать на «внутренних» страницах
ACTIVE_ALIAS = {"item_details": "lost_found", "add_item": "lost_found"}


class Sidebar(ctk.CTkFrame):
    WIDTH = 240

    def __init__(self, master, app):
        super().__init__(master, width=self.WIDTH, corner_radius=0, fg_color=C["surface"])
        self.pack_propagate(False)
        self.app = app
        self.buttons, self.badges = {}, {}

        logo(self).pack(anchor="w", padx=24, pady=(24, 20))
        for key, icon, text in NAV_ITEMS:
            self._add_nav(key, icon, text)
        if app.user.role == "admin":
            self._add_nav(*ADMIN_ITEM)

        # --- нижняя часть ---
        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", padx=12, pady=16)

        self.theme_btn = ctk.CTkButton(
            bottom, text=self._theme_text(), height=38, corner_radius=10, border_width=1,
            border_color=C["border"], fg_color=C["bg"], hover_color=C["hover"],
            text_color=C["text_soft"], font=font(13, "bold"), anchor="w",
            command=self._toggle_theme)
        self.theme_btn.pack(fill="x", pady=(0, 8))
        # переключатель языка — такая же кнопка, как у темы: показывает язык, на который переключит
        self.lang_btn = ctk.CTkButton(
            bottom, text="  " + ("Қазақша" if i18n.get_lang() == "ru" else "Русский"), height=38,
            corner_radius=10, border_width=1, border_color=C["border"], fg_color=C["bg"],
            hover_color=C["hover"], text_color=C["text_soft"], font=font(13, "bold"), anchor="w",
            command=lambda: app.set_language("kk" if i18n.get_lang() == "ru" else "ru"))
        self.lang_btn.pack(fill="x", pady=(0, 12))

        user_row = ctk.CTkFrame(bottom, fg_color="transparent")
        user_row.pack(fill="x")
        self.avatar_lbl = ctk.CTkLabel(user_row, text="", image=art.user_avatar(app.user, 38))
        self.avatar_lbl.pack(side="left")
        names = ctk.CTkFrame(user_row, fg_color="transparent")
        names.pack(side="left", padx=10)
        self.name_lbl = label(names, app.user.name, 13, "bold", anchor="w")
        self.name_lbl.pack(anchor="w")
        role = tr("Администратор") if app.user.role == "admin" else tr("Студент")
        label(names, role, 11, color="muted", anchor="w").pack(anchor="w")
        ctk.CTkButton(user_row, text="", width=32, height=32, corner_radius=8,
                      image=get_icon("logout", C["muted"], 18), fg_color="transparent",
                      hover_color=C["hover"], command=app.logout).pack(side="right")

    # ----- навигация -----
    def _add_nav(self, key, icon, text):
        btn = ctk.CTkButton(
            self, text="  " + tr(text), image=get_icon(icon, C["muted"], 18), anchor="w",
            height=40, corner_radius=10, fg_color="transparent", hover_color=C["hover"],
            text_color=C["text_soft"], font=font(14, "bold"),
            command=lambda k=key: self.app.navigate(k, reset=True))
        btn.pack(fill="x", padx=12, pady=2)
        self.buttons[key] = (btn, icon)
        self.badges[key] = ctk.CTkLabel(self, text="", width=24, height=20, corner_radius=10,
                                        fg_color=C["accent"], text_color="#FFFFFF", font=font(11, "bold"))

    def set_active(self, key):
        key = ACTIVE_ALIAS.get(key, key)
        for k, (btn, icon) in self.buttons.items():
            active = k == key
            btn.configure(
                fg_color=C["accent_soft"] if active else "transparent",
                text_color=C["accent_text"] if active else C["text_soft"],
                image=get_icon(icon, C["accent_text"] if active else C["muted"], 18))

    def set_badges(self, **counts):
        """set_badges(chat=2, notifications=5) — красные кружки с числом на пунктах меню."""
        for key, count in counts.items():
            if key not in self.buttons:
                continue
            badge = self.badges[key]
            if count > 0:
                badge.configure(text=str(min(count, 99)))
                badge.place(in_=self.buttons[key][0], relx=1.0, x=-12, rely=0.5, anchor="e")
            else:
                badge.place_forget()

    def refresh_user(self):
        self.avatar_lbl.configure(image=art.user_avatar(self.app.user, 38))
        self.name_lbl.configure(text=self.app.user.name)

    # ----- тема -----
    def _theme_text(self):
        return "  " + (tr("Тёмная тема") if ctk.get_appearance_mode() == "Light" else tr("Светлая тема"))

    def sync_theme(self):
        self.theme_btn.configure(text=self._theme_text())

    def _toggle_theme(self):
        self.app.toggle_theme()
