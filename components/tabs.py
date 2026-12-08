"""Вкладки-«таблетки»: Tabs(parent, [("key1", "Один"), ("key2", "Два")], command).
command получает КЛЮЧ выбранной вкладки (он не зависит от языка), подпись — только для показа."""
import customtkinter as ctk

from components.ui import C, font


class Tabs(ctk.CTkFrame):
    def __init__(self, master, items, command, initial=None):
        super().__init__(master, fg_color=C["surface_alt"], corner_radius=12)
        self.command = command
        keys = [k for k, _ in items]
        self.value = initial if initial in keys else keys[0]
        self.buttons = {}
        for key, text in items:
            btn = ctk.CTkButton(self, text=text, height=34, corner_radius=9, font=font(13, "bold"),
                                command=lambda k=key: self.select(k))
            btn.pack(side="left", padx=3, pady=3)
            self.buttons[key] = btn
        self._style()

    def _style(self):
        for v, btn in self.buttons.items():
            active = v == self.value
            btn.configure(fg_color=C["accent"] if active else "transparent",
                          hover_color=C["accent_hover"] if active else C["hover"],
                          text_color="#FFFFFF" if active else C["text_soft"])

    def select(self, value, call=True):
        self.value = value
        self._style()
        if call:
            self.command(value)
