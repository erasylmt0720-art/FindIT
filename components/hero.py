"""Большой баннер на главной: градиент (или ваше фото), приветствие и две кнопки."""
import customtkinter as ctk

from components import art
from components.ui import font
from services.i18n import tr

HEIGHT = 168


class Hero(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent", height=HEIGHT)
        self.pack_propagate(False)
        self.app = app
        self._banner_w, self._job = 0, None

        self.name = app.user.name.split()[0]
        self.title = art.greeting(self.name)
        self.caption = art.today_caption()
        self.subtitle = tr("Вот что происходит в университете сегодня")

        self.label = ctk.CTkLabel(self, text="", width=900, height=HEIGHT, fg_color="transparent")
        self.label.place(x=0, y=0)

        # кнопки лежат поверх картинки (у них свой сплошной цвет, прозрачность не нужна)
        ctk.CTkButton(self.label, text=tr("Я потерял вещь"), width=170, height=42, corner_radius=12,
                      fg_color="#FFFFFF", hover_color="#EDEDFB", text_color="#3E3EB0",
                      font=font(14, "bold"),
                      command=lambda: app.navigate("add_item", kind="lost")
                      ).place(relx=1.0, rely=1.0, x=-28, y=-26, anchor="se")
        ctk.CTkButton(self.label, text=tr("Я нашёл вещь"), width=160, height=42, corner_radius=12,
                      fg_color="#1B1B4B", hover_color="#2A2A66", text_color="#FFFFFF",
                      font=font(14, "bold"),
                      command=lambda: app.navigate("add_item", kind="found")
                      ).place(relx=1.0, rely=1.0, x=-210, y=-26, anchor="se")

        self.bind("<Configure>", self._on_resize)

    def _scale(self):
        try:
            return max(self.winfo_fpixels("1i") / 96, 1.0)
        except Exception:
            return 1.0

    def _on_resize(self, _event=None):
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(120, self._draw_banner)

    def _draw_banner(self):
        self._job = None
        try:
            w = int(self.winfo_width() / self._scale())
        except Exception:
            return
        w = (w // 10) * 10
        if w < 300 or abs(w - self._banner_w) < 10:
            return
        self._banner_w = w
        img = art.hero_image(w, HEIGHT, self.caption, self.title, self.subtitle)
        self.label.configure(image=img, width=w, height=HEIGHT)
