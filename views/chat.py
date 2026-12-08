"""Чат: список диалогов слева, переписка справа. Новые сообщения подтягиваются сами (on_tick)."""
from datetime import datetime
from tkinter import filedialog

import customtkinter as ctk

from components import art
from components.dialogs import info
from components.empty_state import EmptyState
from components.images import get_icon, get_thumb
from components.ui import focus_later, C, bind_click, font, label, primary_button, text_entry
from services import chat_service
from services.i18n import tr


class ChatView(ctk.CTkFrame):
    def __init__(self, master, app, conv_id=None, **kw):
        super().__init__(master, fg_color=C["bg"], corner_radius=0)
        self.app, self.me = app, app.user
        self.conv_id, self.last_id, self._sig, self._hint = None, 0, None, None
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        left = ctk.CTkFrame(self, width=330, corner_radius=0, fg_color=C["surface"])
        left.grid(row=0, column=0, sticky="ns")
        left.pack_propagate(False)
        label(left, tr("Сообщения"), 20, "bold").pack(anchor="w", padx=20, pady=(22, 10))
        self.list = ctk.CTkScrollableFrame(left, fg_color="transparent")
        self.list.pack(fill="both", expand=True, padx=6, pady=(0, 8))

        self.right = ctk.CTkFrame(self, fg_color=C["bg"], corner_radius=0)
        self.right.grid(row=0, column=1, sticky="nsew")

        self._refresh_list(force=True)
        if conv_id:
            self._open(conv_id)
        else:
            self._placeholder()

    # ----- левая колонка -----
    def _refresh_list(self, force=False):
        rows = chat_service.list_conversations(self.me.id)
        sig = tuple((r["conv"].id, r["last"].id, r["unread"], r["conv"].id == self.conv_id) for r in rows)
        if sig == self._sig and not force:
            return
        self._sig = sig
        for w in self.list.winfo_children():
            w.destroy()
        if not rows:
            EmptyState(self.list, "empty_no_messages", tr("Диалогов пока нет"),
                       tr("Откройте объявление и нажмите «Написать автору»."), compact=True).pack(pady=30)
            return
        for r in rows:
            self._conv_row(r)

    def _conv_row(self, r):
        active = r["conv"].id == self.conv_id
        row = ctk.CTkFrame(self.list, corner_radius=12, fg_color=C["accent_soft"] if active else "transparent")
        row.pack(fill="x", pady=2, padx=4)
        ctk.CTkLabel(row, text="", image=art.user_avatar(r["partner"], 40)).pack(side="left", padx=(10, 10), pady=10)
        mid = ctk.CTkFrame(row, fg_color="transparent")
        mid.pack(side="left", fill="x", expand=True, pady=8)
        label(mid, r["partner"].name, 14, "bold", anchor="w").pack(anchor="w")
        preview = (r["last"].text or tr("Фотография")).replace("\n", " ")
        label(mid, preview[:34] + ("…" if len(preview) > 34 else ""), 12, color="muted", anchor="w").pack(anchor="w")
        if r["item"]:
            label(mid, f"«{r['item'].title[:28]}»", 11, color="accent_text", anchor="w").pack(anchor="w")
        if r["unread"]:
            ctk.CTkLabel(row, text=str(r["unread"]), width=22, height=20, corner_radius=10,
                         fg_color=C["accent"], text_color="#FFFFFF", font=font(11, "bold")
                         ).pack(side="right", padx=12)
        bind_click(row, lambda cid=r["conv"].id: self._open(cid))

    # ----- правая часть -----
    def _clear_right(self):
        for w in self.right.winfo_children():
            w.destroy()

    def _placeholder(self):
        self._clear_right()
        EmptyState(self.right, "empty_no_messages", tr("Выберите диалог"),
                   tr("Или откройте объявление и напишите его автору.")).place(relx=0.5, rely=0.45, anchor="center")

    def _open(self, conv_id):
        try:
            conv = chat_service.get_conversation(conv_id, self.me.id)
        except PermissionError:
            return
        self.conv_id, self.last_id, self._hint = conv_id, 0, None
        partner = chat_service.partner_of(conv, self.me.id)
        self._clear_right()

        head = ctk.CTkFrame(self.right, fg_color=C["surface"], corner_radius=0, height=72)
        head.pack(fill="x")
        head.pack_propagate(False)
        ctk.CTkLabel(head, text="", image=art.user_avatar(partner, 42)).pack(side="left", padx=(24, 12))
        names = ctk.CTkFrame(head, fg_color="transparent")
        names.pack(side="left")
        label(names, partner.name, 15, "bold").pack(anchor="w")
        if conv.item:
            link = label(names, tr("Объявление: «{title}»", title=conv.item.title), 12, color="accent_text")
            link.pack(anchor="w")
            bind_click(link, lambda iid=conv.item.id: self.app.navigate("item_details", item_id=iid))
        else:
            label(names, tr("Личный диалог"), 12, color="muted").pack(anchor="w")

        self.msgs = ctk.CTkScrollableFrame(self.right, fg_color="transparent")
        self.msgs.pack(fill="both", expand=True, padx=16, pady=(8, 0))

        bar = ctk.CTkFrame(self.right, fg_color=C["surface"], corner_radius=0)
        bar.pack(fill="x", side="bottom")
        inner = ctk.CTkFrame(bar, fg_color="transparent")
        inner.pack(fill="x", padx=20, pady=14)
        ctk.CTkButton(inner, text="", width=42, height=42, corner_radius=10, border_width=1,
                      border_color=C["border"], fg_color=C["surface"], hover_color=C["hover"],
                      image=get_icon("image", C["text_soft"], 20), command=self._attach).pack(side="left")
        self.entry = text_entry(inner, tr("Напишите сообщение…"), width=200)
        self.entry.pack(side="left", fill="x", expand=True, padx=10)
        self.entry.bind("<Return>", lambda e: self._send())
        primary_button(inner, tr("Отправить"), self._send, width=120).pack(side="left")

        self._load_messages()
        self._refresh_list(force=True)
        focus_later(self.entry, 200)

    def _load_messages(self):
        if self.conv_id is None:
            return
        try:
            msgs = chat_service.get_messages(self.conv_id, self.me.id, self.last_id)
        except PermissionError:
            return
        if self._hint and msgs:
            self._hint.destroy()
            self._hint = None
        if not msgs and self.last_id == 0 and self._hint is None:
            self._hint = label(self.msgs, tr("Напишите первое сообщение"), 13, color="muted")
            self._hint.pack(pady=40)
        for m in msgs:
            self._bubble(m)
            self.last_id = m.id
        if msgs:
            self._scroll_bottom()

    def _bubble(self, m):
        mine = m.sender_id == self.me.id
        row = ctk.CTkFrame(self.msgs, fg_color="transparent")
        row.pack(fill="x", pady=3, padx=6)
        side = "e" if mine else "w"
        bubble = ctk.CTkFrame(row, corner_radius=16, fg_color=C["accent"] if mine else C["surface"],
                              border_width=0 if mine else 1, border_color=C["border"])
        bubble.pack(anchor=side)
        if m.image_path:
            thumb = get_thumb(m.image_path, (280, 220))
            if thumb:
                ctk.CTkLabel(bubble, text="", image=thumb).pack(padx=6, pady=(6, 0))
        if m.text:
            ctk.CTkLabel(bubble, text=m.text, wraplength=340, justify="left", font=font(14),
                         text_color="#FFFFFF" if mine else C["text"]).pack(padx=14, pady=8)
        stamp = m.created_at.strftime("%H:%M" if m.created_at.date() == datetime.now().date() else "%d.%m %H:%M")
        label(row, stamp, 10, color="muted").pack(anchor=side, padx=6)

    def _scroll_bottom(self):
        def go():
            try:
                self.msgs._parent_canvas.yview_moveto(1.0)
            except Exception:
                pass
        self.after(80, go)

    # ----- отправка -----
    def _send(self, image_src=None):
        if self.conv_id is None:
            return
        try:
            chat_service.send_message(self.conv_id, self.me.id, self.entry.get(), image_src)
        except (ValueError, PermissionError) as e:
            if image_src or self.entry.get().strip():
                info(self, tr("Сообщение"), str(e))
            return
        self.entry.delete(0, "end")
        self._load_messages()
        self._refresh_list()

    def _attach(self):
        path = filedialog.askopenfilename(title=tr("Выберите фото"),
                                          filetypes=[(tr("Изображения"), "*.jpg *.jpeg *.png *.webp")])
        if path:
            self._send(image_src=path)

    def on_tick(self):
        self._refresh_list()
        self._load_messages()
