"""Общий каркас прокручиваемой страницы: self.body — сюда добавляем содержимое."""
import customtkinter as ctk

from components.ui import C


class ScrollPage(ctk.CTkScrollableFrame):
    def __init__(self, master, app, **kw):
        super().__init__(master, fg_color=C["bg"], corner_radius=0)
        self.app = app
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=40, pady=32)
        self.after(60, self._to_top)

    def _to_top(self):
        try:
            self._parent_canvas.yview_moveto(0)
        except Exception:
            pass

    def destroy(self):
        """У CustomTkinter внешняя рамка с полосой прокрутки при destroy() иногда остаётся на экране
        («призрак» сдвигает новую страницу вниз). Удаляем её сами."""
        outer = getattr(self, "_parent_frame", None)
        try:
            super().destroy()
        finally:
            if outer is not None:
                try:
                    outer.destroy()
                except Exception:
                    pass

    def on_tick(self):
        """Вызывается каждые несколько секунд (обновление данных). По умолчанию ничего."""
