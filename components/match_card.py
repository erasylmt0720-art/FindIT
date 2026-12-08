"""Карточка возможного совпадения: процент, уровень сходства и объяснение «почему»."""
import customtkinter as ctk

from components.images import get_photo, photo_placeholder
from components.ui import card, kind_tag, label, secondary_button
from services import matching_service
from services.i18n import tr


class MatchCard(ctk.CTkFrame):
    def __init__(self, master, mine, other, score, reasons, on_open):
        """mine — объявление пользователя (можно None), other — найденное совпадение."""
        super().__init__(master, fg_color="transparent")
        box = card(self)
        box.pack(fill="x")

        top = ctk.CTkFrame(box, fg_color="transparent")
        top.pack(fill="x", padx=18, pady=(16, 6))
        pic = get_photo(other.photo_path, (72, 72), 14, True) or photo_placeholder((72, 72), 14, True)
        ctk.CTkLabel(top, text="", image=pic).pack(side="left")
        mid = ctk.CTkFrame(top, fg_color="transparent")
        mid.pack(side="left", padx=14, fill="x", expand=True)
        kind_tag(mid, other.kind).pack(anchor="w")
        title = f"{mine.title}  ↔  {other.title}" if mine else other.title
        label(mid, title, 15, "bold", wraplength=420, justify="left", anchor="w").pack(anchor="w", pady=(4, 0))
        label(mid, matching_service.level(score), 12, color="muted").pack(anchor="w")
        label(top, f"{score}%", 28, "bold", "accent_text").pack(side="right")

        bar = ctk.CTkProgressBar(box, height=8, corner_radius=4)
        from components.ui import C
        bar.configure(fg_color=C["accent_soft"], progress_color=C["accent"])
        bar.set(score / 100)
        bar.pack(fill="x", padx=18, pady=(4, 10))

        label(box, tr("Почему система так считает:"), 12, "bold", "text_soft").pack(anchor="w", padx=18)
        text = "\n".join(f"•  {r}" for r in reasons) or tr("•  Совпадений по признакам мало")
        label(box, text, 13, color="text_soft", justify="left", anchor="w").pack(anchor="w", padx=18, pady=(2, 6))
        label(box, tr("Это возможное совпадение, а не гарантия. Владельца нужно подтвердить."),
              11, color="muted", wraplength=520, justify="left").pack(anchor="w", padx=18)

        secondary_button(box, tr("Открыть объявление"), lambda: on_open(other), width=190, height=36
                         ).pack(anchor="e", padx=18, pady=(8, 16))
