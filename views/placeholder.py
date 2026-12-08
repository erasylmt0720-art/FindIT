"""Заглушка для разделов, которые появятся на следующих этапах."""
import customtkinter as ctk

from components.empty_state import EmptyState
from components.ui import C
from services.i18n import tr


class PlaceholderView(ctk.CTkFrame):
    def __init__(self, master, app, title="Раздел", stage="?", **kw):
        super().__init__(master, fg_color=C["bg"], corner_radius=0)
        box = EmptyState(self, "empty_no_items", title,
                         tr("Этот раздел появится на этапе {stage}.", stage=stage))
        box.place(relx=0.5, rely=0.45, anchor="center")
