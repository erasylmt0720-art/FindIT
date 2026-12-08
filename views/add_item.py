"""Создание и редактирование объявления."""
from datetime import date, datetime
from tkinter import filedialog

import customtkinter as ctk

from components.empty_state import EmptyState
from components.images import get_thumb
from components.ui import (card, kind_tag, label, link_button, option_menu, primary_button,
                           secondary_button, text_box, text_entry)
from services import catalog_service, item_service
from views.base import ScrollPage
from services.i18n import tr


class AddItemView(ScrollPage):
    def __init__(self, master, app, kind="lost", item_id=None, **kw):
        super().__init__(master, app)
        self.me = app.user
        self.item = item_service.get_item(item_id) if item_id else None
        if item_id and (self.item is None or (self.item.user_id != self.me.id and self.me.role != "admin")):
            EmptyState(self.body, "empty_no_results", tr("Нет доступа"),
                       tr("Это объявление не найдено или вы не можете его менять.")).pack(pady=60)
            return
        self.kind = self.item.kind if self.item else kind
        self.photo_src = None
        self.buildings = {catalog_service.building_label(b): b["id"] for b in catalog_service.get_buildings()}
        it = self.item

        link_button(self.body, tr("← Назад"), app.back).pack(anchor="w")
        label(self.body, tr("Редактирование объявления") if it else tr("Новое объявление"), 26, "bold"
              ).pack(anchor="w", pady=(6, 18))

        box = card(self.body)
        box.pack(fill="x")
        f = ctk.CTkFrame(box, fg_color="transparent")
        f.pack(fill="x", padx=28, pady=24)

        # --- тип ---
        if it:
            kind_tag(f, it.kind).pack(anchor="w", pady=(0, 14))
        else:
            from components.tabs import Tabs
            Tabs(f, [("lost", tr("Я потерял вещь")), ("found", tr("Я нашёл вещь"))], self._kind_changed,
                 initial=self.kind).pack(anchor="w", pady=(0, 16))

        self.title_e = self._field(f, tr("Название *"), tr("Например: AirPods Pro, ключи с синим брелоком"))
        if it:
            self.title_e.insert(0, it.title)

        pair = ctk.CTkFrame(f, fg_color="transparent")
        pair.pack(fill="x", pady=(0, 14))
        left = ctk.CTkFrame(pair, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True, padx=(0, 10))
        label(left, tr("Категория *"), 13, "bold", "text_soft").pack(anchor="w")
        names = catalog_service.category_names()
        self.cat_var = ctk.StringVar(value=(catalog_service.category_label(it.category.code, it.category.name)
                                            if it and it.category else names[0] if names else ""))
        option_menu(left, names or [""], variable=self.cat_var, width=260).pack(anchor="w", pady=(6, 0))
        right = ctk.CTkFrame(pair, fg_color="transparent")
        right.pack(side="left")
        label(right, tr("Дата *"), 13, "bold", "text_soft").pack(anchor="w")
        self.date_e = text_entry(right, tr("ДД.ММ.ГГГГ"), width=150)
        self.date_e.pack(pady=(6, 0))
        self.date_e.insert(0, (it.event_date if it else date.today()).strftime("%d.%m.%Y"))

        pair2 = ctk.CTkFrame(f, fg_color="transparent")
        pair2.pack(fill="x", pady=(0, 14))
        left = ctk.CTkFrame(pair2, fg_color="transparent")
        left.pack(side="left", padx=(0, 10))
        label(left, tr("Корпус *"), 13, "bold", "text_soft").pack(anchor="w")
        current_b = next((n for n, i in self.buildings.items() if it and i == it.building_id), tr("Выберите корпус"))
        self.bld_var = ctk.StringVar(value=current_b)
        option_menu(left, list(self.buildings), variable=self.bld_var, width=260
                    ).pack(anchor="w", pady=(6, 0))
        right = ctk.CTkFrame(pair2, fg_color="transparent")
        right.pack(side="left", fill="x", expand=True)
        label(right, tr("Место"), 13, "bold", "text_soft").pack(anchor="w")
        self.place_e = text_entry(right, tr("Аудитория, этаж, столовая…"), width=200)
        self.place_e.pack(fill="x", pady=(6, 0))
        if it:
            self.place_e.insert(0, it.place)

        label(f, tr("Описание"), 13, "bold", "text_soft").pack(anchor="w")
        self.desc = text_box(f, 90, 200)
        self.desc.pack(fill="x", pady=(6, 14))
        if it:
            self.desc.insert("1.0", it.description)

        label(f, tr("Скрытые приметы (видны только вам)"), 13, "bold", "text_soft").pack(anchor="w")
        label(f, tr("Например: царапина на крышке, надпись внутри. В публичном объявлении это не показывается — "
                 "по этим признакам вы подтвердите владение вещью."), 12, color="muted",
              wraplength=640, justify="left").pack(anchor="w", pady=(2, 0))
        self.extra = text_box(f, 70, 200)
        self.extra.pack(fill="x", pady=(6, 14))
        if it:
            self.extra.insert("1.0", it.extra)

        # --- фото ---
        label(f, tr("Фотография"), 13, "bold", "text_soft").pack(anchor="w")
        prow = ctk.CTkFrame(f, fg_color="transparent")
        prow.pack(fill="x", pady=(6, 14))
        secondary_button(prow, tr("Выбрать фото"), self._choose_photo, icon="image", width=170).pack(side="left")
        self.photo_lbl = label(prow, tr("Файл не выбран (JPG, PNG, WEBP до 10 МБ)") if not (it and it.photo_path)
                               else tr("Текущее фото сохранится, если не выбрать новое"), 12, color="muted")
        self.photo_lbl.pack(side="left", padx=14)
        self.preview = ctk.CTkLabel(f, text="")
        self.preview.pack(anchor="w")

        # --- контрольный вопрос (только для «нашёл») ---
        self.control = ctk.CTkFrame(f, fg_color="transparent")
        label(self.control, tr("Контрольный вопрос (по желанию)"), 13, "bold", "text_soft").pack(anchor="w")
        label(self.control, tr("Владелец должен будет ответить на него, чтобы подтвердить, что вещь его. "
                            "Например: «Какого цвета чехол?»"), 12, color="muted",
              wraplength=640, justify="left").pack(anchor="w", pady=(2, 6))
        self.q_e = text_entry(self.control, tr("Вопрос"), width=200)
        self.q_e.pack(fill="x", pady=(0, 8))
        self.a_e = text_entry(self.control, tr("Правильный ответ (хранится в зашифрованном виде)")
                              if not it else tr("Новый ответ (оставьте пустым, чтобы не менять)"), width=200)
        self.a_e.pack(fill="x")
        if it and it.control_question:
            self.q_e.insert(0, it.control_question)
        self.control_anchor = ctk.CTkFrame(f, fg_color="transparent", height=1)
        self.control_anchor.pack()
        self._toggle_control()

        self.error = label(f, "", 13, color="danger", wraplength=640, justify="left", anchor="w", height=20)
        self.error.pack(anchor="w", pady=(10, 6))
        row = ctk.CTkFrame(f, fg_color="transparent")
        row.pack(anchor="w")
        primary_button(row, tr("Сохранить") if it else tr("Опубликовать"), self._submit, width=170).pack(side="left")
        secondary_button(row, tr("Отмена"), app.back, width=110).pack(side="left", padx=10)

    # ----- helpers -----
    def _field(self, parent, title, placeholder):
        label(parent, title, 13, "bold", "text_soft").pack(anchor="w")
        entry = text_entry(parent, placeholder, width=200)
        entry.pack(fill="x", pady=(6, 14))
        return entry

    def _kind_changed(self, value):
        self.kind = value
        self._toggle_control()

    def _toggle_control(self):
        if self.kind == "found":
            self.control.pack(fill="x", pady=(0, 6), before=self.control_anchor)
        else:
            self.control.pack_forget()

    def _choose_photo(self):
        path = filedialog.askopenfilename(
            title=tr("Выберите фото"), filetypes=[(tr("Изображения"), "*.jpg *.jpeg *.png *.webp")])
        if not path:
            return
        thumb = get_thumb(path, (220, 160))
        if thumb is None:
            self.error.configure(text=tr("Не удалось открыть изображение"))
            return
        self.photo_src = path
        self.photo_lbl.configure(text=path.replace("\\", "/").split("/")[-1])
        self.preview.configure(image=thumb)
        self.error.configure(text="")

    def _submit(self):
        try:
            when = datetime.strptime(self.date_e.get().strip(), "%d.%m.%Y").date()
        except ValueError:
            self.error.configure(text=tr("Дата должна быть в формате ДД.ММ.ГГГГ"))
            return
        if self.bld_var.get() not in self.buildings:
            self.error.configure(text=tr("Выберите корпус"))
            return
        common = dict(
            title=self.title_e.get(), category_code=catalog_service.code_by_name(self.cat_var.get()) or "other",
            description=self.desc.get("1.0", "end"), event_date=when,
            building_id=self.buildings.get(self.bld_var.get()), place=self.place_e.get(),
            extra=self.extra.get("1.0", "end"), photo_src=self.photo_src,
            control_question=self.q_e.get() if self.kind == "found" else "",
            control_answer=self.a_e.get() if self.kind == "found" else "")
        try:
            if self.item:
                item_service.update_item(self.me.id, self.item.id, **common)
                item_id = self.item.id
            else:
                item_id = item_service.create_item(self.me.id, self.kind, **common)
        except (ValueError, PermissionError) as e:
            self.error.configure(text=str(e))
            return
        self.app.navigate("item_details", item_id=item_id, replace=True)
