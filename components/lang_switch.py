"""Переключатель языка RU | ҚАЗ. Нажатие пересобирает окно на выбранном языке."""
import customtkinter as ctk

from components.ui import C, font
from services import i18n


class LangSwitch(ctk.CTkFrame):
    def __init__(self, master, app, expand=False):
        super().__init__(master, fg_color=C["surface_alt"], corner_radius=10)
        current = i18n.get_lang()
        for code, text in i18n.LANGS.items():
            active = code == current
            ctk.CTkButton(self, text=text, width=52, height=30, corner_radius=8, font=font(12, "bold"),
                          fg_color=C["accent"] if active else "transparent",
                          hover_color=C["accent_hover"] if active else C["hover"],
                          text_color="#FFFFFF" if active else C["text_soft"],
                          command=lambda c=code: app.set_language(c)
                          ).pack(side="left", padx=2, pady=2, expand=expand, fill="x" if expand else None)
