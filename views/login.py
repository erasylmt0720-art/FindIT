"""Экран входа."""
import config
from components.ui import focus_later, label, link_button, primary_button, text_entry
from services import auth_service
from views.auth_layout import AuthLayout

import customtkinter as ctk
from services.i18n import tr


class LoginView(AuthLayout):
    def __init__(self, master, app):
        super().__init__(master, app, "login", panel_first=False)
        self.app = app
        f = self.form
        self.header(tr("С возвращением"), tr("Войдите, чтобы увидеть объявления"))

        label(f, tr("Логин"), 13, "bold", "text_soft").pack(anchor="w")
        self.username = text_entry(f, tr("Ваш логин"))
        self.username.pack(fill="x", pady=(6, 14))

        label(f, tr("Пароль"), 13, "bold", "text_soft").pack(anchor="w")
        self.password = text_entry(f, tr("Ваш пароль"), show="•")
        self.password.pack(fill="x", pady=(6, 8))

        self.error = label(f, "", 13, color="danger", wraplength=360, justify="left",
                           anchor="w", height=20)
        self.error.pack(anchor="w", pady=(0, 8))

        primary_button(f, tr("Войти"), self.submit).pack(fill="x")

        row = ctk.CTkFrame(f, fg_color="transparent")
        row.pack(pady=(16, 0))
        label(row, tr("Нет аккаунта?"), 13, color="muted").pack(side="left")
        link_button(row, tr("Зарегистрироваться"), app.show_register).pack(side="left", padx=(4, 0))

        for entry in (self.username, self.password):
            entry.bind("<Return>", lambda e: self.submit())
        focus_later(self.username)

    def submit(self):
        try:
            user, error = auth_service.login(self.username.get(), self.password.get())
        except Exception as e:           # любая неожиданность — видна прямо в окне и пишется в лог
            self.error.configure(text=tr("Не удалось войти: {text}", text=str(e)[:160]))
            raise
        if error:
            self.error.configure(text=error)
            return
        self.app.on_login(user)
