"""Окно приложения FindIt (запускается из main.py)."""
import sys
import time
import traceback
from tkinter import messagebox

import customtkinter as ctk

import config
from components.toast import show_toast
from database.db import init_db
from services import (auth_service, chat_service, i18n, notification_service, settings_service,
                      verification_service)
from views.login import LoginView
from views.main_shell import MainShell
from views.notifications import open_notification
from views.register import RegisterView
from views.verification import VerificationView
from services.i18n import tr

POLL_MS = 4000   # как часто проверяем новые сообщения и уведомления


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode(settings_service.get_theme())
        i18n.set_lang(settings_service.get_lang())
        self.title(config.APP_NAME)
        self.user = None
        self.view = None
        self._poll_job = None
        self._last_note = 0
        self._last_chat = 0
        self._last_popup = 0
        self.show_login()

    # ----- любые ошибки в окне: пишем в findit_error.log и показываем понятное окно -----
    def report_callback_exception(self, exc, val, tb):
        text = "".join(traceback.format_exception(exc, val, tb))
        print(text, file=sys.stderr)
        harmless = "bad window path name" in str(val) or "invalid command name" in str(val)
        try:
            with open(config.BASE_DIR / "findit_error.log", "a", encoding="utf-8") as f:
                f.write(time.strftime("%d.%m.%Y %H:%M:%S") + "\n" + text + "\n")
        except OSError:
            pass
        if not harmless and time.time() - self._last_popup > 3:        # не засыпаем окнами при повторах
            self._last_popup = time.time()
            messagebox.showerror(tr("Ошибка в FindIt"),
                                 tr("Что-то пошло не так. Пришлите этот текст разработчику:\n\n") + text[-1500:])

    # ----- вспомогательное -----
    def _set_view(self, view):
        if self.view is not None:
            self.view.destroy()
        self.view = view
        self.view.pack(fill="both", expand=True)

    def _resize_window(self, width, height, resizable, min_size=None):
        self.resizable(resizable, resizable)
        if min_size:
            self.minsize(*min_size)
        x = max((self.winfo_screenwidth() - width) // 2, 0)
        y = max((self.winfo_screenheight() - height) // 3, 0)
        self.geometry(f"{width}x{height}+{x}+{y}")

    # ----- экраны -----
    def show_login(self):
        self._stop_polling()
        self.user = None
        self._resize_window(1040, 740, resizable=False)
        self._set_view(LoginView(self, self))

    def show_register(self):
        self._resize_window(1040, 740, resizable=False)
        self._set_view(RegisterView(self, self))

    def on_login(self, user):
        self.user = user
        if not verification_service.is_verified(user):
            self.show_verification()          # без подтверждения студбилетом приложение не открывается
            return
        self._resize_window(1280, 800, resizable=True, min_size=(1000, 640))
        self._set_view(MainShell(self, self))
        self._start_polling()

    def show_verification(self, keep_user=False):
        """Экран загрузки студенческого билета (пока аккаунт не подтверждён)."""
        self._stop_polling()
        if not keep_user and self.user is not None:
            self.user = auth_service.get_user(self.user.id) or self.user
        self._resize_window(1040, 740, resizable=False)
        self._set_view(VerificationView(self, self))

    def logout(self):
        self.show_login()

    def navigate(self, key, **kwargs):
        if isinstance(self.view, MainShell):
            self.view.navigate(key, **kwargs)

    def back(self):
        if isinstance(self.view, MainShell):
            self.view.back()

    def reload_user(self):
        """Перечитать данные пользователя из базы (после смены имени/фото)."""
        if self.user:
            self.user = auth_service.get_user(self.user.id)
            if isinstance(self.view, MainShell):
                self.view.sidebar.refresh_user()

    def set_language(self, code):
        """Переключить язык интерфейса (ru / kk) и пересобрать текущий экран."""
        if code == i18n.get_lang():
            return
        i18n.set_lang(code)
        settings_service.set_lang(code)
        if isinstance(self.view, MainShell):
            current, history = self.view.current, list(self.view.history)
            self._set_view(MainShell(self, self, start=current, history=history))
            self._stop_polling()
            self._poll_job = self.after(100, self._poll)      # сразу обновить счётчики
        elif isinstance(self.view, RegisterView):
            self.show_register()
        elif isinstance(self.view, VerificationView):
            self.show_verification()
        else:
            self.show_login()

    def toggle_theme(self):
        new = "dark" if ctk.get_appearance_mode() == "Light" else "light"
        ctk.set_appearance_mode(new)
        settings_service.set_theme(new)
        if isinstance(self.view, MainShell):
            self.view.sidebar.sync_theme()
        return new

    # ----- фоновая проверка новых сообщений и уведомлений -----
    def _start_polling(self):
        self._stop_polling()
        self._last_note = notification_service.latest_id(self.user.id)
        self._last_chat = chat_service.unread_total(self.user.id)
        self._poll_job = self.after(300, self._poll)

    def _stop_polling(self):
        if self._poll_job:
            self.after_cancel(self._poll_job)
            self._poll_job = None

    def _poll(self):
        self._poll_job = None
        if self.user is None or not isinstance(self.view, MainShell):
            return
        try:
            uid, shell = self.user.id, self.view
            fresh_user = auth_service.get_user(uid)
            if fresh_user is None or fresh_user.is_blocked:
                self.show_login()
                return
            if not verification_service.is_verified(fresh_user):   # подтверждение отозвали
                self.user = fresh_user
                self.show_verification()
                return
            unread_chat = chat_service.unread_total(uid)
            shell.sidebar.set_badges(chat=unread_chat, notifications=notification_service.unread_count(uid))

            if unread_chat > self._last_chat:
                show_toast(self, tr("Новое сообщение в чате"), lambda: self.navigate("chat", reset=True))
            self._last_chat = unread_chat

            fresh = [n for n in notification_service.new_since(uid, self._last_note)]
            if fresh:
                self._last_note = max(n.id for n in fresh)
                other = [n for n in fresh if n.kind != "message"]
                if other:
                    n = other[-1]
                    show_toast(self, notification_service.render(n), lambda n=n: open_notification(self, n))

            page = shell.page
            if page is not None and hasattr(page, "on_tick"):
                page.on_tick()
        except Exception:
            pass  # фоновая проверка не должна ронять приложение
        self._poll_job = self.after(POLL_MS, self._poll)


def run():
    init_db()
    App().mainloop()
