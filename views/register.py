"""Экран регистрации."""
import customtkinter as ctk

import config
from components.ui import focus_later, label, link_button, primary_button, text_entry
from services import auth_service
from views.auth_layout import AuthLayout
from services.i18n import tr


class RegisterView(AuthLayout):
    def __init__(self, master, app):
        super().__init__(master, app, "register", panel_first=True)
        self.app = app
        f = self.form
        self.header(tr("Создать аккаунт"), tr("Это займёт меньше минуты"))

        def field(title, placeholder, show=None, parent=None, width=360):
            parent = parent or f
            box = ctk.CTkFrame(parent, fg_color="transparent")
            label(box, title, 13, "bold", "text_soft").pack(anchor="w")
            entry = text_entry(box, placeholder, show=show, width=width)
            entry.pack(fill="x", pady=(6, 0))
            return box, entry

        box, self.name = field(tr("Имя"), tr("Как вас зовут"))
        box.pack(fill="x", pady=(0, 12))
        box, self.username = field(tr("Логин"), tr("Латиница, цифры, _ и ."))
        box.pack(fill="x", pady=(0, 12))

        pair = ctk.CTkFrame(f, fg_color="transparent")
        pair.pack(fill="x", pady=(0, 12))
        box1, self.password = field(tr("Пароль"), tr("От 8 символов"), "•", pair, 170)
        box2, self.password2 = field(tr("Повторите"), tr("Ещё раз"), "•", pair, 170)
        box1.pack(side="left")
        box2.pack(side="right")

        box, self.contact = field(tr("Контакт для связи"), tr("Telegram или телефон"))
        box.pack(fill="x", pady=(0, 6))

        self.error = label(f, "", 13, color="danger", wraplength=360, justify="left",
                           anchor="w", height=20)
        self.error.pack(anchor="w", pady=(0, 6))

        primary_button(f, tr("Зарегистрироваться"), self.submit).pack(fill="x")

        row = ctk.CTkFrame(f, fg_color="transparent")
        row.pack(pady=(14, 0))
        label(row, tr("Уже есть аккаунт?"), 13, color="muted").pack(side="left")
        link_button(row, tr("Войти"), app.show_login).pack(side="left", padx=(4, 0))

        for entry in (self.name, self.username, self.password, self.password2, self.contact):
            entry.bind("<Return>", lambda e: self.submit())
        focus_later(self.name)

    def submit(self):
        user, error = auth_service.register(
            self.name.get(), self.username.get(), self.password.get(),
            self.password2.get(), self.contact.get())
        if error:
            self.error.configure(text=error)
            return
        self.app.on_login(user)  # сразу входим в приложение
