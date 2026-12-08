"""Базовые «кирпичики» интерфейса: шрифты, кнопки, поля, теги, логотип.
Хотите изменить вид всех кнопок или полей — правьте здесь."""
from functools import lru_cache

import customtkinter as ctk

import config
from services import i18n
from components import art
from components.images import get_icon

C = config.COLORS


@lru_cache(maxsize=None)
def font(size=13, weight="normal"):
    return ctk.CTkFont(family=config.FONT_FAMILY, size=size, weight=weight)


def label(master, text, size=13, weight="normal", color="text", **kw):
    return ctk.CTkLabel(master, text=text, font=font(size, weight),
                        text_color=C[color], **kw)


def primary_button(master, text, command=None, icon=None, **kw):
    image = get_icon(icon, ("#FFFFFF", "#FFFFFF"), 18) if icon else None
    opts = dict(height=42, corner_radius=10, fg_color=C["accent"], hover_color=C["accent_hover"],
                text_color="#FFFFFF", font=font(14, "bold"))
    opts.update(kw)   # любые параметры можно переопределить: primary_button(..., height=36)
    return ctk.CTkButton(master, text=text if not icon else f"  {text}", command=command,
                         image=image, **opts)


def secondary_button(master, text, command=None, icon=None, **kw):
    image = get_icon(icon, C["text_soft"], 18) if icon else None
    opts = dict(height=42, corner_radius=10, border_width=1, border_color=C["border"],
                fg_color=C["surface"], hover_color=C["hover"], text_color=C["text"],
                font=font(14, "bold"))
    opts.update(kw)
    return ctk.CTkButton(master, text=text if not icon else f"  {text}", command=command,
                         image=image, **opts)


def link_button(master, text, command=None, **kw):
    return ctk.CTkButton(master, text=text, command=command, width=10, height=24,
                         fg_color="transparent", hover_color=C["bg"],
                         text_color=C["accent_text"], font=font(13, "bold"), **kw)


def text_entry(master, placeholder="", show=None, width=360, **kw):
    if show:
        kw["show"] = show
    entry = ctk.CTkEntry(master, placeholder_text=placeholder, width=width, height=42,
                         corner_radius=10, border_width=1, fg_color=C["surface"],
                         border_color=C["border"], text_color=C["text"],
                         placeholder_text_color=C["muted"], font=font(14), **kw)
    # подсветка рамки акцентным цветом, когда поле активно
    entry.bind("<FocusIn>", lambda e: entry.configure(border_color=C["accent"]))
    entry.bind("<FocusOut>", lambda e: entry.configure(border_color=C["border"]))
    return entry


def card(master, **kw):
    return ctk.CTkFrame(master, corner_radius=14, border_width=1,
                        fg_color=C["surface"], border_color=C["border"], **kw)


def kind_tag(master, kind):
    """Цветной ярлык «Потеряно» / «Найдено»."""
    key = "lost" if kind == "lost" else "found"
    return ctk.CTkLabel(master, text=f"  {i18n.kind_label(key)}  ", height=22,
                        corner_radius=99, fg_color=C[f"{key}_bg"],
                        text_color=C[f"{key}_fg"], font=font(11, "bold"))


def logo(master, text_color="text"):
    row = ctk.CTkFrame(master, fg_color="transparent")
    ctk.CTkLabel(row, text="", image=art.logo_tile(34)).pack(side="left")
    label(row, "FindIt", 19, "bold", text_color).pack(side="left", padx=(10, 0))
    return row


def danger_button(master, text, command=None, **kw):
    opts = dict(height=42, corner_radius=10, fg_color=C["danger_btn"], hover_color=C["danger_hover"],
                text_color="#FFFFFF", font=font(14, "bold"))
    opts.update(kw)
    return ctk.CTkButton(master, text=text, command=command, **opts)


def option_menu(master, values, variable=None, command=None, width=180):
    return ctk.CTkOptionMenu(master, values=values, variable=variable, command=command,
                             width=width, height=38, corner_radius=10,
                             fg_color=C["surface_alt"], button_color=C["surface_alt"],
                             button_hover_color=C["hover"], text_color=C["text"],
                             dropdown_fg_color=C["surface"], dropdown_text_color=C["text"],
                             dropdown_hover_color=C["hover"], font=font(13),
                             dropdown_font=font(13))


def text_box(master, height=90, width=360):
    return ctk.CTkTextbox(master, height=height, width=width, corner_radius=10, border_width=1,
                          fg_color=C["surface"], border_color=C["border"], text_color=C["text"],
                          font=font(14))


def page_header(master, title, subtitle=None):
    """Заголовок страницы. Возвращает (строка, правая часть для кнопок)."""
    row = ctk.CTkFrame(master, fg_color="transparent")
    row.pack(fill="x", pady=(0, 20))
    left = ctk.CTkFrame(row, fg_color="transparent")
    left.pack(side="left")
    label(left, title, 26, "bold").pack(anchor="w")
    if subtitle:
        label(left, subtitle, 14, color="muted", wraplength=640, justify="left").pack(anchor="w", pady=(4, 0))
    right = ctk.CTkFrame(row, fg_color="transparent")
    right.pack(side="right")
    return row, right


def pill(master, text, bg_key="accent_soft", fg_key="accent_text"):
    return ctk.CTkLabel(master, text=f"  {text}  ", height=22, corner_radius=99,
                        fg_color=C[bg_key], text_color=C[fg_key], font=font(11, "bold"))


def bind_click(widget, callback):
    """Сделать виджет и всё внутри него кликабельным."""
    widget.bind("<Button-1>", lambda e: callback())
    for child in widget.winfo_children():
        bind_click(child, callback)


def focus_later(widget, ms=150):
    """Поставить курсор в поле через ms миллисекунд. Если окно к тому времени закрыли/сменили — ничего не делать."""
    def go():
        try:
            if widget.winfo_exists():
                widget.focus()
        except Exception:
            pass
    try:
        widget.after(ms, go)
    except Exception:
        pass
