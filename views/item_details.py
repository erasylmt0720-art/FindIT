"""Страница объявления: фото, описание, автор, действия, возможные совпадения."""
import customtkinter as ctk

import config
from components.dialogs import ask_text, confirm, info
from components.empty_state import EmptyState
from components.images import get_icon, get_photo, photo_placeholder
from components.match_card import MatchCard
from components.ui import (C, card, danger_button, font, kind_tag, label, link_button, option_menu,
                           pill, primary_button, secondary_button)
from components import art
from services import catalog_service, i18n, chat_service, item_service, matching_service
from views.base import ScrollPage
from services.i18n import tr

STATUS_STYLE = {"active": ("accent_soft", "accent_text"), "in_progress": ("warn_bg", "warn_fg"),
                "returned": ("found_bg", "found_fg")}


class ItemDetailsView(ScrollPage):
    def __init__(self, master, app, item_id=None, **kw):
        super().__init__(master, app)
        self.me = app.user
        link_button(self.body, tr("← Назад"), app.back).pack(anchor="w")
        self.item = item_service.get_item(item_id) if item_id else None
        if self.item is None:
            EmptyState(self.body, "empty_no_results", tr("Объявление не найдено"),
                       tr("Возможно, оно было удалено.")).pack(pady=60)
            return
        it = self.item
        self.is_owner = it.user_id == self.me.id
        self.is_admin = self.me.role == "admin"

        cols = ctk.CTkFrame(self.body, fg_color="transparent")
        cols.pack(fill="x", pady=(10, 0))
        cols.grid_columnconfigure(1, weight=1)

        pic = get_photo(it.photo_path, (380, 300), 18, True) or photo_placeholder((380, 300), 18, True)
        ctk.CTkLabel(cols, text="", image=pic).grid(row=0, column=0, sticky="n")
        info_col = ctk.CTkFrame(cols, fg_color="transparent")
        info_col.grid(row=0, column=1, sticky="nsew", padx=(32, 0))

        tags = ctk.CTkFrame(info_col, fg_color="transparent")
        tags.pack(anchor="w")
        kind_tag(tags, it.kind).pack(side="left")
        bg, fg = STATUS_STYLE.get(it.status, STATUS_STYLE["active"])
        pill(tags, i18n.status_label(it.status), bg, fg).pack(side="left", padx=8)
        label(info_col, it.title, 28, "bold", wraplength=460, justify="left", anchor="w"
              ).pack(anchor="w", pady=(10, 10))

        building = catalog_service.get_building_name(it.building_id)
        self._row(info_col, "list", catalog_service.category_label(it.category.code, it.category.name) if it.category else tr("Без категории"))
        self._row(info_col, "calendar", it.event_date.strftime("%d.%m.%Y"))
        self._row(info_col, "pin", building + (f" · {it.place}" if it.place else ""))
        label(info_col, it.description or tr("Описание не указано."), 14,
              color="text_soft" if it.description else "muted", wraplength=460, justify="left", anchor="w"
              ).pack(anchor="w", pady=(12, 14))

        # автор
        author = card(info_col)
        author.pack(fill="x", pady=(0, 14))
        arow = ctk.CTkFrame(author, fg_color="transparent")
        arow.pack(fill="x", padx=16, pady=14)
        ctk.CTkLabel(arow, text="", image=art.user_avatar(it.author, 44)).pack(side="left")
        names = ctk.CTkFrame(arow, fg_color="transparent")
        names.pack(side="left", padx=12)
        label(names, it.author.name, 14, "bold").pack(anchor="w")
        note = tr("Контакты скрыты — общайтесь через чат")
        if self.is_admin or self.is_owner:
            note = tr("Контакт: {text}", text=it.author.contact)
        label(names, note, 12, color="muted").pack(anchor="w")

        self._actions(info_col)

        # скрытые данные — только автору и администратору
        if self.is_owner or self.is_admin:
            if it.extra or it.control_question:
                hidden = card(self.body)
                hidden.pack(fill="x", pady=(24, 0))
                label(hidden, tr("Скрытые данные (видны только автору и администратору)"), 14, "bold"
                      ).pack(anchor="w", padx=20, pady=(16, 4))
                if it.extra:
                    label(hidden, tr("Приметы: {text}", text=it.extra), 13, color="text_soft", wraplength=760,
                          justify="left").pack(anchor="w", padx=20, pady=(0, 4))
                if it.control_question:
                    label(hidden, tr("Контрольный вопрос: {text}", text=it.control_question), 13, color="text_soft",
                          wraplength=760, justify="left").pack(anchor="w", padx=20, pady=(0, 4))
                ctk.CTkFrame(hidden, fg_color="transparent", height=10).pack()

            self._matches()

    # ----- блоки -----
    def _row(self, parent, icon, text):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(anchor="w", pady=3)
        ctk.CTkLabel(row, text="", image=get_icon(icon, C["muted"], 18)).pack(side="left")
        label(row, text, 14, color="text_soft", wraplength=440, justify="left").pack(side="left", padx=(10, 0))

    def _actions(self, parent):
        it = self.item
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(anchor="w", fill="x")

        if not self.is_owner:
            primary_button(row, tr("Написать автору"), self._open_chat, icon="chat", width=190).pack(side="left")
            if it.kind == "found" and it.control_question:
                secondary_button(row, tr("Это моя вещь"), self._claim, width=150).pack(side="left", padx=10)
            self.fav_btn = secondary_button(row, self._fav_text(), self._toggle_fav, width=190)
            self.fav_btn.pack(side="left")
            link_button(parent, tr("Пожаловаться на объявление"), self._report).pack(anchor="w", pady=(10, 0))

        if self.is_owner or self.is_admin:
            if self.is_owner:
                pass
            srow = ctk.CTkFrame(parent, fg_color="transparent")
            srow.pack(anchor="w", pady=(0, 0))
            label(srow, tr("Статус:"), 13, "bold", "text_soft").pack(side="left", padx=(0, 10))
            var = ctk.StringVar(value=i18n.status_label(it.status))
            option_menu(srow, [text for _, text in i18n.status_options()], variable=var,
                        command=self._status_changed, width=200).pack(side="left")
            brow = ctk.CTkFrame(parent, fg_color="transparent")
            brow.pack(anchor="w", pady=(12, 0))
            secondary_button(brow, tr("Изменить"), lambda: self.app.navigate("add_item", item_id=it.id),
                             width=130).pack(side="left")
            danger_button(brow, tr("Удалить"), self._delete, width=130).pack(side="left", padx=10)

    def _matches(self):
        label(self.body, tr("Возможные совпадения"), 20, "bold").pack(anchor="w", pady=(32, 12))
        found = matching_service.matches_for_item(self.item.id)
        if not found:
            label(self.body, tr("Похожих объявлений пока нет. Мы сообщим, когда они появятся."), 14, color="muted"
                  ).pack(anchor="w")
            return
        for other, score, reasons in found:
            MatchCard(self.body, self.item, other, score, reasons,
                      lambda o: self.app.navigate("item_details", item_id=o.id)).pack(fill="x", pady=(0, 12))

    # ----- действия -----
    def _fav_text(self):
        return tr("Убрать из избранного") if item_service.is_favorite(self.me.id, self.item.id) else tr("В избранное")

    def _toggle_fav(self):
        item_service.toggle_favorite(self.me.id, self.item.id)
        self.fav_btn.configure(text=self._fav_text())

    def _open_chat(self):
        try:
            conv_id = chat_service.get_or_create_conversation(self.me.id, self.item.user_id, self.item.id)
        except ValueError as e:
            info(self, tr("Чат"), str(e))
            return
        self.app.navigate("chat", conv_id=conv_id)

    def _claim(self):
        answer = ask_text(self, tr("Подтвердите, что вещь ваша"), self.item.control_question,
                          placeholder=tr("Ваш ответ"), ok=tr("Проверить"))
        if not answer:
            return
        try:
            ok = item_service.verify_owner(self.me.id, self.item.id, answer)
        except ValueError as e:
            info(self, tr("Проверка"), str(e))
            return
        if ok:
            info(self, tr("Ответ верный"), tr("Автор получил уведомление, статус стал «В процессе возврата». "
                                       "Теперь напишите ему, чтобы договориться о встрече."))
            self._open_chat()
        else:
            info(self, tr("Ответ не совпал"), tr("Ответ не совпал с ответом автора. Проверьте и попробуйте ещё раз."))

    def _report(self):
        reason = ask_text(self, tr("Пожаловаться"), tr("Опишите, что не так с этим объявлением (спам, обман, "
                                                 "чужие данные…)."), multiline=True, ok=tr("Отправить жалобу"))
        if not reason:
            return
        try:
            item_service.report_item(self.me.id, self.item.id, reason)
        except ValueError as e:
            info(self, tr("Жалоба"), str(e))
            return
        info(self, tr("Спасибо"), tr("Жалоба отправлена администраторам."))

    def _status_changed(self, label_text):
        try:
            item_service.set_status(self.me.id, self.item.id, {text: code for code, text in i18n.status_options()}[label_text])
        except (ValueError, PermissionError) as e:
            info(self, tr("Статус"), str(e))
        self.app.navigate("item_details", item_id=self.item.id, replace=True)

    def _delete(self):
        if confirm(self, tr("Удалить объявление?"), tr("Это действие нельзя отменить."), ok=tr("Удалить"), danger=True):
            try:
                item_service.delete_item(self.me.id, self.item.id)
            except (ValueError, PermissionError) as e:
                info(self, tr("Удаление"), str(e))
                return
            self.app.back()
