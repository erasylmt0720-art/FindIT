"""Общий каркас экранов входа и регистрации: форма + большая панель с картинкой.
Картинка панели рисуется в components/art.py (или берётся из вашего фото).
Форма — это self.form, в неё добавляют поля LoginView и RegisterView."""
import customtkinter as ctk

from components import art
from components.lang_switch import LangSwitch
from components.ui import C, label, logo

PANEL_W, PANEL_H = 460, 740


class AuthLayout(ctk.CTkFrame):
    def __init__(self, master, app, variant, panel_first=False):
        super().__init__(master, fg_color=C["bg"], corner_radius=0)
        form_col, panel_col = (1, 0) if panel_first else (0, 1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(form_col, weight=1)
        self.grid_columnconfigure(panel_col, weight=0, minsize=PANEL_W)

        ctk.CTkLabel(self, text="", image=art.auth_panel(variant, PANEL_W, PANEL_H),
                     width=PANEL_W, height=PANEL_H, corner_radius=0
                     ).grid(row=0, column=panel_col, sticky="nsew")

        area = ctk.CTkFrame(self, fg_color="transparent")
        area.grid(row=0, column=form_col, sticky="nsew")
        self.form = ctk.CTkFrame(area, fg_color="transparent")
        self.form.place(relx=0.5, rely=0.5, anchor="center")
        LangSwitch(area, app).place(relx=1.0, x=-24, y=20, anchor="ne")   # RU | ҚАЗ

    def header(self, title, subtitle):
        logo(self.form).pack(anchor="w", pady=(0, 22))
        label(self.form, title, 28, "bold").pack(anchor="w")
        label(self.form, subtitle, 14, color="muted").pack(anchor="w", pady=(4, 20))
