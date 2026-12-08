"""Профиль: фото, мои объявления, избранное, история возврата, настройки."""
from tkinter import filedialog

import customtkinter as ctk

from components import art
from components.cards import CardGrid
from components.dialogs import info
from components.empty_state import EmptyState
from components.lang_switch import LangSwitch
from components.tabs import Tabs
from components.ui import (C, card, danger_button, font, label, pill, primary_button, secondary_button,
                           text_entry)
from services import auth_service, item_service
from views.base import ScrollPage
from services.i18n import tr


class ProfileView(ScrollPage):
    def __init__(self, master, app, tab="items", **kw):
        super().__init__(master, app)
        self.me = app.user
        head = card(self.body)
        head.pack(fill="x")
        row = ctk.CTkFrame(head, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=22)
        ctk.CTkLabel(row, text="", image=art.user_avatar(self.me, 88)).pack(side="left")
        names = ctk.CTkFrame(row, fg_color="transparent")
        names.pack(side="left", padx=18)
        label(names, self.me.name, 22, "bold").pack(anchor="w")
        label(names, f"@{self.me.username}", 13, color="muted").pack(anchor="w")
        pills = ctk.CTkFrame(names, fg_color="transparent")
        pills.pack(anchor="w", pady=(6, 0))
        pill(pills, tr("Администратор") if self.me.role == "admin" else tr("Студент")).pack(side="left")
        if self.me.role != "admin" and self.me.verification_status == "approved":
            pill(pills, "✓ " + tr("Студбилет подтверждён"), "found_bg", "found_fg").pack(side="left", padx=(6, 0))
        label(pills, "  " + tr("В FindIt с {date}", date=self.me.created_at.strftime("%d.%m.%Y")), 12, color="muted").pack(side="left")
        secondary_button(row, tr("Сменить фото"), self._change_photo, width=150).pack(side="right")

        self.tabs = Tabs(self.body, [("items", tr("Мои объявления")), ("favorites", tr("Избранное")),
                                      ("history", tr("История")), ("settings", tr("Настройки"))],
                         self._tab, initial=tab)
        self.tabs.pack(anchor="w", pady=18)
        self.content = ctk.CTkFrame(self.body, fg_color="transparent")
        self.content.pack(fill="x")
        self._tab(tab)

    def _tab(self, name):
        for w in self.content.winfo_children():
            w.destroy()
        if name == "settings":
            self._settings()
            return
        items = {"items": item_service.user_items, "favorites": item_service.favorite_items,
                 "history": item_service.returned_history}[name](self.me.id)
        if items:
            CardGrid(self.content, items, lambda it: self.app.navigate("item_details", item_id=it.id)
                     ).pack(fill="x")
            return
        text = {"items": (tr("Вы пока ничего не публиковали"), tr("Создайте первое объявление.")),
                "favorites": (tr("В избранном пусто"), tr("Откройте объявление и нажмите «В избранное».")),
                "history": (tr("История возвратов пуста"), tr("Сюда попадут вещи со статусом «Возвращено»."))}[name]
        EmptyState(self.content, "empty_no_items", text[0], text[1],
                   action_text=tr("Создать объявление") if name == "items" else None,
                   action=lambda: self.app.navigate("add_item", kind="lost")).pack(pady=24)

    # ----- настройки -----
    def _settings(self):
        wrap = ctk.CTkFrame(self.content, fg_color="transparent")
        wrap.pack(fill="x")

        box = card(wrap)
        box.pack(fill="x", pady=(0, 16))
        f = ctk.CTkFrame(box, fg_color="transparent")
        f.pack(fill="x", padx=24, pady=20)
        label(f, tr("Данные профиля"), 16, "bold").pack(anchor="w", pady=(0, 12))
        label(f, tr("Имя"), 13, "bold", "text_soft").pack(anchor="w")
        self.name_e = text_entry(f, tr("Имя"), width=380)
        self.name_e.pack(anchor="w", pady=(6, 12))
        self.name_e.insert(0, self.me.name)
        label(f, tr("Контакт для связи (виден только вам и администратору)"), 13, "bold", "text_soft").pack(anchor="w")
        self.contact_e = text_entry(f, tr("Telegram или телефон"), width=380)
        self.contact_e.pack(anchor="w", pady=(6, 12))
        self.contact_e.insert(0, self.me.contact)
        self.profile_msg = label(f, "", 13, color="danger", height=20, anchor="w")
        self.profile_msg.pack(anchor="w")
        primary_button(f, tr("Сохранить"), self._save_profile, width=150).pack(anchor="w", pady=(6, 0))

        box = card(wrap)
        box.pack(fill="x", pady=(0, 16))
        f = ctk.CTkFrame(box, fg_color="transparent")
        f.pack(fill="x", padx=24, pady=20)
        label(f, tr("Смена пароля"), 16, "bold").pack(anchor="w", pady=(0, 12))
        self.old_e = text_entry(f, tr("Текущий пароль"), show="•", width=380)
        self.new_e = text_entry(f, tr("Новый пароль (от 8 символов)"), show="•", width=380)
        self.new2_e = text_entry(f, tr("Повторите новый пароль"), show="•", width=380)
        for e in (self.old_e, self.new_e, self.new2_e):
            e.pack(anchor="w", pady=(0, 10))
        self.pw_msg = label(f, "", 13, color="danger", height=20, anchor="w")
        self.pw_msg.pack(anchor="w")
        primary_button(f, tr("Сменить пароль"), self._save_password, width=170).pack(anchor="w", pady=(6, 0))

        box = card(wrap)
        box.pack(fill="x")
        f = ctk.CTkFrame(box, fg_color="transparent")
        f.pack(fill="x", padx=24, pady=20)
        label(f, tr("Оформление и аккаунт"), 16, "bold").pack(anchor="w", pady=(0, 12))
        switch = ctk.CTkSwitch(f, text=tr("Тёмная тема"), font=font(14), text_color=C["text"],
                               progress_color=C["accent"], command=self.app.toggle_theme)
        if ctk.get_appearance_mode() == "Dark":
            switch.select()
        switch.pack(anchor="w", pady=(0, 14))
        label(f, tr("Язык интерфейса"), 13, "bold", "text_soft").pack(anchor="w")
        LangSwitch(f, self.app).pack(anchor="w", pady=(6, 14))
        danger_button(f, tr("Выйти из аккаунта"), self.app.logout, width=190).pack(anchor="w")

    def _save_profile(self):
        try:
            auth_service.update_profile(self.me.id, self.name_e.get(), self.contact_e.get())
        except ValueError as e:
            self.profile_msg.configure(text=str(e))
            return
        self.app.reload_user()
        info(self, tr("Готово"), tr("Профиль сохранён."))
        self.app.navigate("profile", tab="settings", replace=True)

    def _save_password(self):
        try:
            auth_service.change_password(self.me.id, self.old_e.get(), self.new_e.get(), self.new2_e.get())
        except ValueError as e:
            self.pw_msg.configure(text=str(e))
            return
        for e in (self.old_e, self.new_e, self.new2_e):
            e.delete(0, "end")
        self.pw_msg.configure(text="")
        info(self, tr("Готово"), tr("Пароль изменён."))

    def _change_photo(self):
        path = filedialog.askopenfilename(title=tr("Выберите фото профиля"),
                                          filetypes=[(tr("Изображения"), "*.jpg *.jpeg *.png *.webp")])
        if not path:
            return
        try:
            auth_service.set_avatar(self.me.id, path)
        except ValueError as e:
            info(self, tr("Фото профиля"), str(e))
            return
        self.app.reload_user()
        self.app.navigate("profile", replace=True)
