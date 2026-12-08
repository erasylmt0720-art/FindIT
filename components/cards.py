"""Карточка объявления и сетка карточек (число колонок зависит от ширины окна)."""
import customtkinter as ctk

import config
from components.images import get_photo, photo_placeholder
from components.ui import C, bind_click, font, kind_tag, label
from services import catalog_service, i18n


class ItemCard(ctk.CTkFrame):
    WIDTH = 224
    PHOTO_H = 128

    def __init__(self, master, item, on_open):
        super().__init__(master, width=self.WIDTH, corner_radius=16, border_width=1,
                         fg_color=C["surface"], border_color=C["border"])
        self.item = item
        size = (self.WIDTH - 2, self.PHOTO_H)

        pic = get_photo(item.photo_path, size) or photo_placeholder(size)
        ctk.CTkLabel(self, text="", image=pic).pack(padx=1, pady=(1, 0))

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="x", padx=14, pady=(10, 14))
        kind_tag(body, item.kind).pack(anchor="w")
        label(body, item.title, 15, "bold", wraplength=190, justify="left",
              anchor="w").pack(anchor="w", pady=(8, 2))
        building = catalog_service.get_building_name(item.building_id)
        label(body, f"{building} · {item.event_date.strftime('%d.%m.%Y')}", 12,
              color="muted", wraplength=190, justify="left").pack(anchor="w")
        label(body, i18n.status_label(item.status), 12,
              color="text_soft").pack(anchor="w", pady=(4, 0))

        bind_click(self, lambda: on_open(item))
        self._bind_hover(self)

    # подсветка рамки при наведении курсора
    def _bind_hover(self, widget):
        widget.bind("<Enter>", lambda e: self.configure(border_color=C["accent"]))
        widget.bind("<Leave>", lambda e: self.after(25, self._check_hover))
        for child in widget.winfo_children():
            self._bind_hover(child)

    def _check_hover(self):
        try:
            w = self.winfo_containing(*self.winfo_pointerxy())
        except Exception:
            w = None
        inside = False
        while w is not None:
            if w is self:
                inside = True
                break
            w = getattr(w, "master", None)
        self.configure(border_color=C["accent"] if inside else C["border"])


class CardGrid(ctk.CTkFrame):
    """Раскладывает карточки по сетке и перестраивает её при изменении ширины."""
    GAP = 16

    def __init__(self, master, items, on_open):
        super().__init__(master, fg_color="transparent")
        self.cards = [ItemCard(self, it, on_open) for it in items]
        self._cols = 0
        self.bind("<Configure>", self._relayout)

    def _scale(self):
        try:
            return max(self.winfo_fpixels("1i") / 96, 1.0)  # масштаб экрана (100%, 125%, 150%)
        except Exception:
            return 1.0

    def _relayout(self, _event=None):
        width = self.winfo_width() / self._scale()
        cols = max(1, int((width + self.GAP) // (ItemCard.WIDTH + self.GAP)))
        if cols == self._cols:
            return
        self._cols = cols
        for i, card in enumerate(self.cards):
            card.grid(row=i // cols, column=i % cols, padx=(0, self.GAP),
                      pady=(0, self.GAP), sticky="n")
