"""Админ-панель: статистика и графики, пользователи, объявления, жалобы, категории.
Доступ проверяется и здесь (интерфейс), и в services/admin_service.py (настоящая защита)."""
import customtkinter as ctk

from components import charts
from components.dialogs import ask_text, confirm, info, show_image
from components.empty_state import EmptyState
from components.fmt import fmt_dt
from components.tabs import Tabs
from components.ui import (C, card, font, kind_tag, label, page_header, pill, primary_button,
                           text_entry)
from components.images import get_thumb
from services import admin_service, catalog_service, item_service, verification_service
from views.base import ScrollPage
from services.i18n import tr


def small_button(parent, text, command, danger=False):
    return ctk.CTkButton(parent, text=text, command=command, height=32, corner_radius=8, font=font(12, "bold"),
                         fg_color=C["danger_btn"] if danger else C["surface_alt"],
                         hover_color=C["danger_hover"] if danger else C["hover"],
                         text_color="#FFFFFF" if danger else C["text"])


class AdminView(ScrollPage):
    def __init__(self, master, app, tab="stats", **kw):
        super().__init__(master, app)
        self.me = app.user
        if self.me.role != "admin":
            EmptyState(self.body, "empty_no_results", tr("Нет доступа"),
                       tr("Админ-панель доступна только администраторам.")).pack(pady=60)
            return
        page_header(self.body, tr("Админ-панель"), tr("Управление пользователями, объявлениями и жалобами"))
        pending = verification_service.pending_count()
        verify_title = tr("Проверка студентов") + (f" ({pending})" if pending else "")
        self.tabs = Tabs(self.body, [("stats", tr("Статистика")), ("verify", verify_title),
                                      ("users", tr("Пользователи")), ("items", tr("Объявления")),
                                      ("reports", tr("Жалобы")), ("categories", tr("Категории"))],
                         self._tab, initial=tab)
        self.tabs.pack(anchor="w", pady=(0, 18))
        self.content = ctk.CTkFrame(self.body, fg_color="transparent")
        self.content.pack(fill="x")
        self._tab(tab)

    def _tab(self, name):
        for w in self.content.winfo_children():
            w.destroy()
        try:
            {"stats": self._stats, "verify": self._verify, "users": self._users, "items": self._items,
             "reports": self._reports, "categories": self._categories}[name]()
        except PermissionError as e:
            info(self, tr("Доступ"), str(e))

    def _refresh(self):
        self._tab(self.tabs.value)

    def _row_card(self):
        box = card(self.content)
        box.pack(fill="x", pady=(0, 10))
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=14)
        return row

    # ----- статистика -----
    def _stats(self):
        data = admin_service.overview(self.me.id)
        grid = ctk.CTkFrame(self.content, fg_color="transparent")
        grid.pack(fill="x")
        for i, (title, key) in enumerate(((tr("Пользователи"), "users"), (tr("Объявления"), "items"),
                                          (tr("Активные"), "active"), (tr("Возвращено"), "returned"),
                                          (tr("Жалобы"), "reports"))):
            grid.grid_columnconfigure(i, weight=1, uniform="s")
            box = card(grid)
            box.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 6, 0 if i == 4 else 6))
            label(box, title, 12, color="muted").pack(anchor="w", padx=16, pady=(14, 0))
            label(box, str(data[key]), 26, "bold").pack(anchor="w", padx=16, pady=(0, 14))

        cd = admin_service.chart_data(self.me.id)
        charts_row = ctk.CTkFrame(self.content, fg_color="transparent")
        charts_row.pack(fill="x", pady=(18, 0))
        specs = [(tr("Где чаще всего теряют вещи (по корпусам)"), charts.bar_chart(cd["by_building"])),
                 (tr("Объявления по категориям"), charts.bar_chart(cd["by_category"], charts.PINK)),
                 (tr("Динамика за 14 дней"), charts.line_chart(cd["labels"], cd["lost"], cd["found"]))]
        for i, (title, img) in enumerate(specs):
            charts_row.grid_columnconfigure(i % 2, weight=1, uniform="c")
            box = card(charts_row)
            box.grid(row=i // 2, column=i % 2, sticky="nsew", padx=(0 if i % 2 == 0 else 8, 8 if i % 2 == 0 else 0),
                     pady=(0, 16))
            label(box, title, 14, "bold").pack(anchor="w", padx=18, pady=(14, 4))
            if img:
                ctk.CTkLabel(box, text="", image=img).pack(padx=10, pady=(0, 12))
            else:
                label(box, tr("Пока недостаточно данных"), 13, color="muted").pack(pady=40)

    # ----- проверка студенческих билетов -----
    def _verify(self):
        users = verification_service.list_pending(self.me.id)
        if not users:
            EmptyState(self.content, "empty_no_results", tr("Новых заявок нет"),
                       tr("Здесь появятся студенты, которые загрузили фото студенческого билета.")).pack(pady=30)
            return
        label(self.content, tr("Сверьте ФИО на билете с именем в профиле и проверьте срок действия."),
              13, color="muted").pack(anchor="w", pady=(0, 12))
        for user in users:
            box = card(self.content)
            box.pack(fill="x", pady=(0, 12))
            row = ctk.CTkFrame(box, fg_color="transparent")
            row.pack(fill="x", padx=18, pady=16)
            img = get_thumb(user.student_card_path, (260, 165))
            pic = ctk.CTkLabel(row, text="" if img else tr("Нет фото"), image=img, width=260, height=165,
                               fg_color=C["surface_alt"] if img is None else "transparent", corner_radius=12,
                               cursor="hand2")
            pic.pack(side="left")
            pic.bind("<Button-1>", lambda e, u=user: show_image(self, tr("Студенческий: {name}", name=u.name),
                                                                u.student_card_path))
            texts = ctk.CTkFrame(row, fg_color="transparent")
            texts.pack(side="left", padx=18, fill="both", expand=True)
            label(texts, user.name, 16, "bold").pack(anchor="w")
            label(texts, f"@{user.username}  ·  {user.contact}", 13, color="muted").pack(anchor="w", pady=(2, 0))
            when = user.card_submitted_at or user.created_at
            label(texts, tr("Отправлено: {date}", date=fmt_dt(when)), 12, color="muted").pack(anchor="w", pady=(2, 10))
            btns = ctk.CTkFrame(texts, fg_color="transparent")
            btns.pack(anchor="w")
            primary_button(btns, tr("Подтвердить"), lambda u=user: self._approve(u), width=150, height=36
                           ).pack(side="left")
            small_button(btns, tr("Отклонить"), lambda u=user: self._reject(u), True).pack(side="left", padx=8)
            small_button(btns, tr("Открыть фото"), lambda u=user: show_image(
                self, tr("Студенческий: {name}", name=u.name), u.student_card_path)).pack(side="left")

    def _approve(self, user):
        self._safe_verify(lambda: verification_service.approve(self.me.id, user.id))

    def _reject(self, user):
        reason = ask_text(self, tr("Отклонить заявку"),
                          tr("Напишите причину — студент увидит её и сможет загрузить новое фото:"),
                          placeholder=tr("Например: фото размыто, не видно ФИО"), ok=tr("Отклонить"))
        if reason is None:
            return
        self._safe_verify(lambda: verification_service.reject(self.me.id, user.id, reason))

    def _safe_verify(self, action):
        """После решения пересобираем страницу, чтобы обновился счётчик во вкладке."""
        try:
            action()
        except (ValueError, PermissionError) as e:
            info(self, tr("Ошибка"), str(e))
        self.app.navigate("admin", tab="verify", replace=True)

    # ----- пользователи -----
    def _users(self):
        for user, n in admin_service.list_users(self.me.id):
            row = self._row_card()
            texts = ctk.CTkFrame(row, fg_color="transparent")
            texts.pack(side="left")
            label(texts, f"{user.name}  (@{user.username})", 14, "bold").pack(anchor="w")
            label(texts, tr("Объявлений: {n}", n=n) + f"  ·  {user.created_at.strftime('%d.%m.%Y')}  ·  {user.contact}",
                  12, color="muted").pack(anchor="w")
            tags = ctk.CTkFrame(row, fg_color="transparent")
            tags.pack(side="left", padx=14)
            if user.role == "admin":
                pill(tags, tr("админ")).pack(side="left")
            if user.is_blocked:
                pill(tags, tr("заблокирован"), "lost_bg", "lost_fg").pack(side="left", padx=4)
            if user.role != "admin":
                vs = user.verification_status
                bg, fg = {"approved": ("found_bg", "found_fg"), "pending": ("warn_bg", "warn_fg")}.get(
                    vs, ("lost_bg", "lost_fg"))
                pill(tags, verification_service.status_label(vs), bg, fg).pack(side="left", padx=4)
            if user.id == self.me.id:
                continue
            btns = ctk.CTkFrame(row, fg_color="transparent")
            btns.pack(side="right")
            small_button(btns, tr("Удалить объявления"), lambda u=user: self._wipe(u), True).pack(side="left", padx=4)
            if user.role != "admin" and user.verification_status == "approved":
                small_button(btns, tr("Снять подтверждение"), lambda u=user: self._revoke(u)).pack(side="left", padx=4)
            small_button(btns, tr("Разблокировать") if user.is_blocked else tr("Заблокировать"),
                         lambda u=user: self._block(u)).pack(side="left", padx=4)
            small_button(btns, tr("Снять админа") if user.role == "admin" else tr("Сделать админом"),
                         lambda u=user: self._role(u)).pack(side="left", padx=4)

    def _revoke(self, user):
        reason = ask_text(self, tr("Снять подтверждение"),
                          tr("Пользователь {name} не сможет пользоваться приложением, пока снова не загрузит "
                             "студенческий. Причина:", name=user.name), ok=tr("Снять"))
        if reason is not None:
            self._safe(lambda: verification_service.reject(self.me.id, user.id, reason))

    def _block(self, user):
        self._safe(lambda: admin_service.set_blocked(self.me.id, user.id, not user.is_blocked))

    def _role(self, user):
        text = (tr("Пользователь {name} станет обычным пользователем.", name=user.name) if user.role == "admin"
                else tr("Пользователь {name} станет администратором.", name=user.name))
        if confirm(self, tr("Сменить роль?"), text):
            self._safe(lambda: admin_service.set_role(self.me.id, user.id, "user" if user.role == "admin" else "admin"))

    def _wipe(self, user):
        if confirm(self, tr("Удалить все объявления?"),
                   tr("Все объявления пользователя {name} будут удалены (например, спам).", name=user.name),
                   ok=tr("Удалить"), danger=True):
            self._safe(lambda: admin_service.delete_user_items(self.me.id, user.id))

    def _safe(self, action):
        try:
            action()
        except (ValueError, PermissionError) as e:
            info(self, tr("Ошибка"), str(e))
        self._refresh()

    # ----- объявления -----
    def _items(self):
        items = item_service.search_items(status="all", limit=80)
        if not items:
            EmptyState(self.content, "empty_no_items", tr("Объявлений нет"), "").pack(pady=30)
        for it in items:
            row = self._row_card()
            kind_tag(row, it.kind).pack(side="left")
            texts = ctk.CTkFrame(row, fg_color="transparent")
            texts.pack(side="left", padx=14)
            label(texts, it.title, 14, "bold").pack(anchor="w")
            label(texts, f"{it.author.name}  ·  {fmt_dt(it.created_at)}", 12, color="muted").pack(anchor="w")
            btns = ctk.CTkFrame(row, fg_color="transparent")
            btns.pack(side="right")
            small_button(btns, tr("Удалить"), lambda i=it: self._delete_item(i), True).pack(side="left", padx=4)
            small_button(btns, tr("Открыть"), lambda i=it: self.app.navigate("item_details", item_id=i.id)
                         ).pack(side="left", padx=4)

    def _delete_item(self, it):
        if confirm(self, tr("Удалить объявление?"), tr("«{title}» будет удалено навсегда.", title=it.title), ok=tr("Удалить"), danger=True):
            self._safe(lambda: item_service.delete_item(self.me.id, it.id))

    # ----- жалобы -----
    def _reports(self):
        reports = admin_service.list_reports(self.me.id)
        if not reports:
            EmptyState(self.content, "empty_no_results", tr("Открытых жалоб нет"), tr("Всё спокойно.")).pack(pady=30)
        for r in reports:
            row = self._row_card()
            texts = ctk.CTkFrame(row, fg_color="transparent")
            texts.pack(side="left")
            label(texts, f"«{r.item.title}»", 14, "bold").pack(anchor="w")
            label(texts, tr("Причина: {text}", text=r.reason), 13, color="text_soft", wraplength=520, justify="left").pack(anchor="w")
            label(texts, tr("От {name}", name=r.reporter.name) + f"  ·  {fmt_dt(r.created_at)}", 12, color="muted").pack(anchor="w")
            btns = ctk.CTkFrame(row, fg_color="transparent")
            btns.pack(side="right")
            small_button(btns, tr("Удалить объявление"), lambda r=r: self._delete_reported(r), True).pack(side="left", padx=4)
            small_button(btns, tr("Закрыть жалобу"), lambda r=r: self._safe(
                lambda: admin_service.close_report(self.me.id, r.id))).pack(side="left", padx=4)
            small_button(btns, tr("Открыть"), lambda r=r: self.app.navigate("item_details", item_id=r.item_id)
                         ).pack(side="left", padx=4)

    def _delete_reported(self, r):
        if confirm(self, tr("Удалить объявление?"), tr("«{title}» будет удалено вместе с жалобами.", title=r.item.title),
                   ok=tr("Удалить"), danger=True):
            self._safe(lambda: item_service.delete_item(self.me.id, r.item_id))

    # ----- категории -----
    def _categories(self):
        add = card(self.content)
        add.pack(fill="x", pady=(0, 14))
        arow = ctk.CTkFrame(add, fg_color="transparent")
        arow.pack(fill="x", padx=18, pady=14)
        self.new_cat = text_entry(arow, tr("Название новой категории"), width=300)
        self.new_cat.pack(side="left")
        primary_button(arow, tr("Добавить"), self._add_category, width=130).pack(side="left", padx=10)

        for cat, n in admin_service.list_categories(self.me.id):
            row = self._row_card()
            label(row, catalog_service.category_label(cat.code, cat.name), 14, "bold").pack(side="left")
            label(row, "  ·  " + tr("объявлений: {n}", n=n), 12, color="muted").pack(side="left")
            btns = ctk.CTkFrame(row, fg_color="transparent")
            btns.pack(side="right")
            if cat.code != "other":
                small_button(btns, tr("Удалить"), lambda c=cat: self._del_category(c), True).pack(side="left", padx=4)
            small_button(btns, tr("Переименовать"), lambda c=cat: self._rename(c)).pack(side="left", padx=4)

    def _add_category(self):
        name = self.new_cat.get()
        self._safe(lambda: admin_service.add_category(self.me.id, name))

    def _rename(self, cat):
        name = ask_text(self, tr("Переименовать категорию"), tr("Новое название:"), initial=catalog_service.category_label(cat.code, cat.name), ok=tr("Сохранить"))
        if name:
            self._safe(lambda: admin_service.rename_category(self.me.id, cat.code, name))

    def _del_category(self, cat):
        if confirm(self, tr("Удалить категорию?"), tr("Категория «{name}» будет удалена.", name=catalog_service.category_label(cat.code, cat.name)), ok=tr("Удалить"), danger=True):
            self._safe(lambda: admin_service.delete_category(self.me.id, cat.code))
