"""Экран подтверждения аккаунта: загрузка фото студенческого билета.
Показывается вместо приложения, пока администратор не подтвердит аккаунт.
Без подтверждения нельзя ни искать, ни добавлять вещи — приложение просто не открывается."""
from tkinter import filedialog

import customtkinter as ctk

from components.images import get_thumb
from components.ui import C, label, link_button, pill, primary_button, secondary_button
from services import auth_service, verification_service
from services.i18n import tr
from views.auth_layout import AuthLayout

CHECK_MS = 5000          # как часто проверяем, не подтвердил ли администратор
PREVIEW = (340, 180)


class VerificationView(AuthLayout):
    def __init__(self, master, app):
        super().__init__(master, app, "register", panel_first=True)
        self.app = app
        self.user = app.user
        self.photo_src = None
        self._job = None
        f = self.form
        status = self.user.verification_status

        if status == "pending":
            self.header(tr("Заявка на проверке"), tr("Осталось дождаться администратора"))
        else:
            self.header(tr("Подтвердите, что вы студент"), tr("Без этого приложение недоступно"))

        row = ctk.CTkFrame(f, fg_color="transparent")
        row.pack(anchor="w", pady=(0, 12))
        label(row, tr("Статус:") + " ", 13, color="muted").pack(side="left")
        colors = {"pending": ("warn_bg", "warn_fg"), "rejected": ("lost_bg", "lost_fg")}
        bg, fg = colors.get(status, ("accent_soft", "accent_text"))
        pill(row, verification_service.status_label(status), bg, fg).pack(side="left")

        if status == "pending":
            text = tr("Мы получили фото вашего студенческого билета. Как только администратор его "
                      "проверит, приложение откроется автоматически.")
        else:
            text = tr("Загрузите чёткое фото студенческого билета: должны быть видны ФИО, фото и "
                      "срок действия. Фото увидит только администратор.")
        label(f, text, 13, color="text_soft", wraplength=360, justify="left").pack(anchor="w", pady=(0, 10))

        if status == "rejected":
            note = self.user.verification_note or tr("Причина не указана")
            box = ctk.CTkFrame(f, fg_color=C["lost_bg"], corner_radius=10)
            box.pack(fill="x", pady=(0, 12))
            label(box, tr("Заявка отклонена: {text}", text=note), 13, color="lost_fg", wraplength=330,
                  justify="left").pack(anchor="w", padx=14, pady=10)
            label(f, tr("Загрузите новое фото и отправьте ещё раз."), 13, color="muted").pack(anchor="w", pady=(0, 8))

        # превью: новое выбранное фото или уже отправленное
        self.preview = ctk.CTkLabel(f, text="")
        self.preview.pack(anchor="w", pady=(0, 10))
        if status == "pending" and self.user.student_card_path:
            img = get_thumb(self.user.student_card_path, PREVIEW)
            if img is not None:
                self.preview.configure(image=img)

        self.file_lbl = label(f, "", 12, color="muted", anchor="w")
        if status != "pending":
            self.file_lbl.configure(text=tr("Файл не выбран (JPG, PNG, WEBP до 10 МБ)"))
            self.file_lbl.pack(anchor="w", pady=(0, 8))

        self.error = label(f, "", 13, color="danger", wraplength=360, justify="left", anchor="w", height=20)
        self.error.pack(anchor="w", pady=(0, 6))

        if status == "pending":
            primary_button(f, tr("Проверить статус"), self._check_now).pack(fill="x")
            secondary_button(f, tr("Заменить фото"), self._replace).pack(fill="x", pady=(10, 0))
        else:
            secondary_button(f, tr("Выбрать фото студенческого"), self._choose, icon="image").pack(fill="x")
            self.send_btn = primary_button(f, tr("Отправить на проверку"), self._submit, state="disabled")
            self.send_btn.pack(fill="x", pady=(10, 0))

        bottom = ctk.CTkFrame(f, fg_color="transparent")
        bottom.pack(pady=(14, 0))
        label(bottom, tr("Вошли как {name}.", name=self.user.name), 13, color="muted").pack(side="left")
        link_button(bottom, tr("Выйти"), app.logout).pack(side="left", padx=(4, 0))

        if status == "pending":
            self._job = self.after(CHECK_MS, self._auto_check)

    # ----- выбор и отправка фото -----
    def _choose(self):
        path = filedialog.askopenfilename(title=tr("Фото студенческого билета"),
                                          filetypes=[(tr("Изображения"), "*.jpg *.jpeg *.png *.webp")])
        if not path:
            return
        img = get_thumb(path, PREVIEW)
        if img is None:
            self.error.configure(text=tr("Не удалось открыть изображение"))
            return
        self.photo_src = path
        self.preview.configure(image=img)
        self.file_lbl.configure(text=path.replace("\\", "/").split("/")[-1])
        self.error.configure(text="")
        self.send_btn.configure(state="normal")

    def _submit(self):
        try:
            user = verification_service.submit_card(self.user.id, self.photo_src)
        except (ValueError, PermissionError) as e:
            self.error.configure(text=str(e))
            return
        self.app.user = user
        self.app.show_verification()

    def _replace(self):
        """Из статуса «на проверке» вернуться к выбору нового фото."""
        self.user.verification_status = "none"     # только для экрана; в базе статус поменяет submit_card
        self.app.show_verification(keep_user=True)

    # ----- проверка, не подтвердили ли нас -----
    def _check_now(self):
        user = auth_service.get_user(self.user.id)
        if user is None or user.is_blocked:
            self.app.logout()
            return
        self.app.user = user
        if verification_service.is_verified(user):
            self.app.on_login(user)
        elif user.verification_status != "pending":
            self.app.show_verification()
        else:
            self.error.configure(text=tr("Пока не проверено. Попробуйте чуть позже."), text_color=C["muted"])

    def _auto_check(self):
        self._job = None
        try:
            user = auth_service.get_user(self.user.id)
            if user is not None and verification_service.is_verified(user):
                self.app.on_login(user)
                return
            if user is not None and user.verification_status == "rejected":
                self.app.user = user
                self.app.show_verification()
                return
        except Exception:
            pass
        self._job = self.after(CHECK_MS, self._auto_check)

    def destroy(self):
        if self._job:
            try:
                self.after_cancel(self._job)
            except Exception:
                pass
            self._job = None
        super().destroy()
