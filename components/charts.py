"""Графики для админ-панели (matplotlib -> картинка). Цвета подходят и светлой, и тёмной теме."""
import io

import matplotlib
matplotlib.use("Agg")  # рисуем в память, без окон
import matplotlib.pyplot as plt  # noqa: E402
import customtkinter as ctk  # noqa: E402
from PIL import Image  # noqa: E402
from services.i18n import tr

THEMES = {"light": {"text": "#3F3F46", "grid": "#E7E7EB"}, "dark": {"text": "#D0D0D8", "grid": "#34343D"}}
ACCENT, PINK, GREEN = "#5B5BD6", "#EC4899", "#22C55E"
W, H = 460, 260


def _render(draw, theme):
    colors = THEMES[theme]
    fig, ax = plt.subplots(figsize=(W / 100, H / 100), dpi=200)
    fig.patch.set_alpha(0)
    ax.set_facecolor("none")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(colors["grid"])
    ax.tick_params(colors=colors["text"], labelsize=7, length=0)
    ax.grid(axis="y", color=colors["grid"], linewidth=0.6)
    ax.set_axisbelow(True)
    draw(ax, colors)
    fig.tight_layout(pad=0.6)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", transparent=True)
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).convert("RGBA")


def _image(draw):
    return ctk.CTkImage(light_image=_render(draw, "light"), dark_image=_render(draw, "dark"), size=(W, H))


def _short(name, n=14):
    return name if len(name) <= n else name[: n - 1] + "…"


def bar_chart(data, color=ACCENT):
    """data: {название: число}. Возвращает CTkImage или None, если данных нет."""
    if not data:
        return None
    items = sorted(data.items(), key=lambda kv: kv[1], reverse=True)[:7]

    def draw(ax, colors):
        ax.bar([_short(k) for k, _ in items], [v for _, v in items], color=color, width=0.55)
        ax.yaxis.get_major_locator().set_params(integer=True)
        for tick in ax.get_xticklabels():
            tick.set_rotation(18)
            tick.set_ha("right")
    return _image(draw)


def line_chart(labels, lost, found):
    if not labels or not (any(lost) or any(found)):
        return None

    def draw(ax, colors):
        ax.plot(labels, lost, color=PINK, linewidth=2, marker="o", markersize=3, label=tr("Потеряно"))
        ax.plot(labels, found, color=GREEN, linewidth=2, marker="o", markersize=3, label=tr("Найдено"))
        ax.yaxis.get_major_locator().set_params(integer=True)
        ax.set_xticks(labels[::2])
        leg = ax.legend(frameon=False, fontsize=7)
        for t in leg.get_texts():
            t.set_color(colors["text"])
    return _image(draw)
