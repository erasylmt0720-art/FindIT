"""Всплывающие окна: confirm (да/нет), info (сообщение), ask_text (ввод текста)."""
import customtkinter as ctk

from components.ui import focus_later, C, danger_button, label, primary_button, secondary_button, text_box, text_entry
from services.i18n import tr


class _Dialog(ctk.CTkToplevel):
    def __init__(self, parent, title):
        super().__init__(parent)
        self.title(title)
        self.configure(fg_color=C["surface"])
        self.resizable(False, False)
        self.result = None
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(padx=26, pady=24)
        self.protocol("WM_DELETE_WINDOW", self.destroy)

    def close(self, result=None):
        self.result = result
        self.destroy()

    def show(self):
        self.update_idletasks()
        root = self.master.winfo_toplevel()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        x = root.winfo_rootx() + (root.winfo_width() - w) // 2
        y = root.winfo_rooty() + (root.winfo_height() - h) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.transient(root)
        self.after(120, self._grab)
        self.wait_window()
        return self.result

    def _grab(self):
        try:
            self.grab_set()
            self.focus_force()
        except Exception:
            pass


def _header(d, title, text):
    label(d.body, title, 18, "bold").pack(anchor="w")
    if text:
        label(d.body, text, 14, color="text_soft", wraplength=380, justify="left").pack(anchor="w", pady=(8, 0))


def confirm(parent, title, text, ok=None, danger=False):
    ok = ok or tr("Да")
    d = _Dialog(parent, title)
    _header(d, title, text)
    row = ctk.CTkFrame(d.body, fg_color="transparent")
    row.pack(fill="x", pady=(20, 0))
    make = danger_button if danger else primary_button
    make(row, ok, lambda: d.close(True), width=130).pack(side="right")
    secondary_button(row, tr("Отмена"), lambda: d.close(False), width=110).pack(side="right", padx=(0, 10))
    return bool(d.show())


def info(parent, title, text):
    d = _Dialog(parent, title)
    _header(d, title, text)
    primary_button(d.body, tr("Понятно"), d.close, width=130).pack(anchor="e", pady=(20, 0))
    d.show()


def show_image(parent, title, rel_path, max_size=(760, 520)):
    """Окно с большой картинкой (например, фото студенческого билета для проверки)."""
    from components.images import get_thumb
    d = _Dialog(parent, title)
    label(d.body, title, 18, "bold").pack(anchor="w", pady=(0, 12))
    img = get_thumb(rel_path, max_size)
    if img is None:
        label(d.body, tr("Не удалось открыть изображение"), 14, color="muted").pack(pady=30)
    else:
        ctk.CTkLabel(d.body, text="", image=img).pack()
    primary_button(d.body, tr("Закрыть"), d.close, width=130).pack(anchor="e", pady=(16, 0))
    d.show()


def ask_text(parent, title, prompt, placeholder="", multiline=False, ok=None, initial=""):
    """Возвращает введённый текст или None, если окно закрыли / нажали «Отмена»."""
    ok = ok or tr("Отправить")
    d = _Dialog(parent, title)
    _header(d, title, prompt)
    if multiline:
        box = text_box(d.body, height=110, width=380)
        box.pack(pady=(14, 0))
        getter = lambda: box.get("1.0", "end").strip()  # noqa: E731
    else:
        box = text_entry(d.body, placeholder, width=380)
        box.pack(pady=(14, 0))
        if initial:
            box.insert(0, initial)
        box.bind("<Return>", lambda e: d.close(box.get().strip()))
        getter = lambda: box.get().strip()  # noqa: E731
    row = ctk.CTkFrame(d.body, fg_color="transparent")
    row.pack(fill="x", pady=(18, 0))
    primary_button(row, ok, lambda: d.close(getter()), width=130).pack(side="right")
    secondary_button(row, tr("Отмена"), lambda: d.close(None), width=110).pack(side="right", padx=(0, 10))
    focus_later(box, 200)
    return d.show()
