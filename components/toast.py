"""Всплывающее уведомление в правом нижнем углу окна."""
import customtkinter as ctk

from components.ui import C, font, label, bind_click


def show_toast(root, text, on_click=None, ms=4500):
    try:
        t = ctk.CTkToplevel(root)
        t.overrideredirect(True)
        t.attributes("-topmost", True)
        t.configure(fg_color=C["accent"])
        box = ctk.CTkFrame(t, corner_radius=12, fg_color=C["surface"], border_width=0)
        box.pack(padx=2, pady=2, fill="both", expand=True)
        label(box, "FindIt", 11, "bold", "accent_text").pack(anchor="w", padx=14, pady=(10, 0))
        label(box, text, 13, wraplength=270, justify="left").pack(anchor="w", padx=14, pady=(2, 12))
        t.update_idletasks()
        w, h = 310, t.winfo_reqheight()
        x = root.winfo_rootx() + root.winfo_width() - w - 24
        y = root.winfo_rooty() + root.winfo_height() - h - 40
        t.geometry(f"{w}x{h}+{x}+{y}")

        def clicked():
            t.destroy()
            if on_click:
                on_click()
        bind_click(box, clicked)
        t.after(ms, lambda: t.winfo_exists() and t.destroy())
    except Exception:
        pass
