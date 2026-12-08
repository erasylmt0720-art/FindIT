"""Уведомления: совпадения, сообщения, смена статуса."""
import customtkinter as ctk

from components.empty_state import EmptyState
from components.fmt import fmt_dt
from components.images import get_icon
from components.ui import C, bind_click, card, label, page_header, secondary_button
from services import notification_service
from views.base import ScrollPage
from services.i18n import tr

ICONS = {"match": "sparkles", "message": "chat", "status": "bell", "system": "bell", "verify": "shield"}


def open_notification(app, n):
    """Открыть то, о чём уведомление (используется и во всплывашках)."""
    notification_service.mark_read(n.id, app.user.id)
    if n.kind == "verify":
        if app.user.role == "admin":
            app.navigate("admin", tab="verify")
        else:
            app.navigate("profile")
    elif n.kind == "message" and n.conversation_id:
        app.navigate("chat", conv_id=n.conversation_id)
    elif n.kind == "match" and (n.other_item_id or n.item_id):
        app.navigate("item_details", item_id=n.other_item_id or n.item_id)
    elif n.item_id:
        app.navigate("item_details", item_id=n.item_id)


class NotificationsView(ScrollPage):
    def __init__(self, master, app, **kw):
        super().__init__(master, app)
        _, right = page_header(self.body, tr("Уведомления"), tr("Совпадения, сообщения и изменения статуса"))
        secondary_button(right, tr("Отметить все как прочитанные"), self._read_all, width=260).pack()

        items = notification_service.list_for_user(app.user.id)
        if not items:
            EmptyState(self.body, "empty_no_results", tr("Уведомлений пока нет"),
                       tr("Здесь появятся новые совпадения, сообщения и изменения статусов.")).pack(pady=40)
            return
        for n in items:
            box = card(self.body)
            box.pack(fill="x", pady=(0, 10))
            if not n.is_read:
                box.configure(border_color=C["accent"], fg_color=C["accent_soft"])
            row = ctk.CTkFrame(box, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=14)
            ctk.CTkLabel(row, text="", width=44, height=44, corner_radius=12,
                         fg_color=C["accent_soft"] if n.is_read else C["surface"],
                         image=get_icon(ICONS.get(n.kind, "bell"), C["accent_text"], 22)).pack(side="left")
            texts = ctk.CTkFrame(row, fg_color="transparent")
            texts.pack(side="left", padx=14, fill="x", expand=True)
            label(texts, notification_service.render(n), 14, "bold" if not n.is_read else "normal", wraplength=620,
                  justify="left", anchor="w").pack(anchor="w")
            label(texts, fmt_dt(n.created_at), 12, color="muted").pack(anchor="w")
            bind_click(box, lambda n=n: open_notification(app, n))

    def _read_all(self):
        notification_service.mark_all_read(self.app.user.id)
        self.app.navigate("notifications", replace=True)
