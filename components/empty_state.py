"""Пустое состояние: иллюстрация + заголовок + пояснение (+ кнопка)."""
import customtkinter as ctk

import config
from components.images import get_picture
from components.ui import label, primary_button


class EmptyState(ctk.CTkFrame):
    def __init__(self, master, image, title, text, action_text=None, action=None, compact=False):
        """image: имя файла из assets/images/empty_states без .png
        (empty_no_items, empty_no_results, empty_no_messages, empty_no_matches)."""
        super().__init__(master, fg_color="transparent")
        size = (210, 152) if compact else (300, 217)   # пропорции файла 360x260
        pic = get_picture(config.EMPTY_DIR / f"{image}.png", size)
        if pic:
            ctk.CTkLabel(self, text="", image=pic).pack(pady=(8, 4))
        label(self, title, 16 if not compact else 14, "bold").pack()
        label(self, text, 13, color="muted", wraplength=300 if not compact else 240,
              justify="center").pack(pady=(4, 12))
        if action_text:
            primary_button(self, action_text, action, icon="plus", width=200).pack(pady=(0, 8))
