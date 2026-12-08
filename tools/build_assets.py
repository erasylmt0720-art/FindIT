"""Рисует иконки, иллюстрации входа и картинки пустых состояний.

Запуск:  python tools/build_assets.py
Все файлы появятся в assets/images/. Можно менять цвета и формы здесь
или просто заменить PNG-файлы своими (с теми же именами).
"""
import math
import os

from PIL import Image, ImageDraw, ImageOps

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "images")
ACCENT = (91, 91, 214, 255)
WHITE = (255, 255, 255, 255)
PALE = (201, 201, 245, 255)


def _canvas(w, h, ss):
    img = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def _save(img, *parts):
    path = os.path.join(ROOT, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)


def _stroke(d, pts, w, fill):
    """Ломаная линия со скруглёнными концами (точки: [(x, y), ...] или [x, y, x, y, ...])."""
    if pts and not isinstance(pts[0], (tuple, list)):
        pts = list(zip(pts[0::2], pts[1::2]))
    d.line(pts, fill=fill, width=int(w), joint="curve")
    r = w / 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=fill)


# ============================ ИКОНКИ (сетка 24x24) ============================
def _pl(d, k, w, c, *pts):
    _stroke(d, [(x * k, y * k) for x, y in pts], w, c)


def _ring(d, k, w, c, x0, y0, x1, y1):
    d.ellipse((x0 * k, y0 * k, x1 * k, y1 * k), outline=c, width=int(w))


def _arc(d, k, w, c, x0, y0, x1, y1, a0, a1):
    d.arc((x0 * k, y0 * k, x1 * k, y1 * k), a0, a1, fill=c, width=int(w))


def _box(d, k, w, c, x0, y0, x1, y1, r):
    d.rounded_rectangle((x0 * k, y0 * k, x1 * k, y1 * k), r * k, outline=c, width=int(w))


def i_home(d, k, w, c):
    _pl(d, k, w, c, (3, 11), (12, 3), (21, 11))
    _pl(d, k, w, c, (5, 9.5), (5, 20), (19, 20), (19, 9.5))
    _pl(d, k, w, c, (10, 20), (10, 14), (14, 14), (14, 20))


def i_list(d, k, w, c):
    _pl(d, k, w, c, (4, 6), (20, 6))
    _pl(d, k, w, c, (4, 12), (20, 12))
    _pl(d, k, w, c, (4, 18), (14, 18))


def i_sparkles(d, k, w, c):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = 9.5 if i % 2 == 0 else 4.2
        pts.append((12 + r * math.cos(ang), 12.5 + r * math.sin(ang)))
    _pl(d, k, w, c, *pts, pts[0])


def i_chat(d, k, w, c):
    _box(d, k, w, c, 3, 4, 21, 17, 3)
    _pl(d, k, w, c, (8, 17), (8, 21), (12, 17))


def i_bell(d, k, w, c):
    _arc(d, k, w, c, 6, 3, 18, 15, 180, 360)
    _pl(d, k, w, c, (6, 9), (6, 15), (4, 17), (20, 17), (18, 15), (18, 9))
    _arc(d, k, w, c, 9.5, 17.5, 14.5, 22, 0, 180)


def i_user(d, k, w, c):
    _ring(d, k, w, c, 8, 3, 16, 11)
    _arc(d, k, w, c, 4, 14, 20, 30, 180, 360)


def i_shield(d, k, w, c):
    _pl(d, k, w, c, (12, 3), (20, 6), (20, 12), (12, 21), (4, 12), (4, 6), (12, 3))


def i_search(d, k, w, c):
    _ring(d, k, w, c, 4, 4, 18, 18)
    _pl(d, k, w, c, (16, 16), (21, 21))


def i_plus(d, k, w, c):
    _pl(d, k, w, c, (12, 5), (12, 19))
    _pl(d, k, w, c, (5, 12), (19, 12))


def i_image(d, k, w, c):
    _box(d, k, w, c, 3, 4, 21, 20, 3)
    d.ellipse((6.5 * k, 7.5 * k, 9.5 * k, 10.5 * k), fill=c)
    _pl(d, k, w, c, (3.5, 17), (9, 12.5), (14, 17), (17, 14.5), (20.5, 17.5))


def i_pin(d, k, w, c):
    _ring(d, k, w, c, 6, 2, 18, 14)
    _pl(d, k, w, c, (8, 13), (12, 21), (16, 13))
    _ring(d, k, w, c, 10, 6, 14, 10)


def i_calendar(d, k, w, c):
    _box(d, k, w, c, 3, 5, 21, 21, 3)
    _pl(d, k, w, c, (3, 10), (21, 10))
    _pl(d, k, w, c, (8, 3), (8, 7))
    _pl(d, k, w, c, (16, 3), (16, 7))


def i_logout(d, k, w, c):
    _pl(d, k, w, c, (9, 4), (4, 4), (4, 20), (9, 20))
    _pl(d, k, w, c, (10, 12), (20, 12))
    _pl(d, k, w, c, (16, 8), (20, 12), (16, 16))


ICONS = {
    "home": i_home, "list": i_list, "sparkles": i_sparkles, "chat": i_chat,
    "bell": i_bell, "user": i_user, "shield": i_shield, "search": i_search,
    "plus": i_plus, "image": i_image, "pin": i_pin, "calendar": i_calendar,
    "logout": i_logout,
}


def render_icon(fn, size, color, stroke=2.0, ss=4):
    S = size * ss
    k = S / 24
    img, d = _canvas(size, size, ss)
    fn(d, k, stroke * k, color)
    return img.resize((size, size), Image.LANCZOS)


def build_icons():
    for name, fn in ICONS.items():
        _save(render_icon(fn, 96, (0, 0, 0, 255)), "icons", f"{name}.png")


# ====================== ИЛЛЮСТРАЦИИ ВХОДА / РЕГИСТРАЦИИ ======================
def auth_illustration(variant):
    W, H, ss = 400, 340, 2
    img, d = _canvas(W, H, ss)
    s = lambda *v: [x * ss for x in v]  # noqa: E731

    d.ellipse(s(50, 20, 350, 320), fill=(255, 255, 255, 26))
    d.ellipse(s(100, 70, 300, 270), fill=(255, 255, 255, 31))
    # лупа
    d.ellipse(s(128, 103, 252, 227), fill=(255, 255, 255, 46), outline=WHITE, width=10 * ss)
    _stroke(d, s(236, 211, 288, 263), 16 * ss, WHITE)
    # ключи
    d.ellipse(s(64, 74, 96, 106), outline=PALE, width=7 * ss)
    _stroke(d, s(92, 102, 132, 142), 7 * ss, PALE)
    _stroke(d, s(122, 132, 134, 120), 7 * ss, PALE)
    _stroke(d, s(130, 140, 140, 130), 7 * ss, PALE)
    # наушники
    d.arc(s(290, 38, 354, 102), 180, 360, fill=PALE, width=7 * ss)
    _stroke(d, s(290, 70, 290, 96), 7 * ss, PALE)
    _stroke(d, s(354, 70, 354, 96), 7 * ss, PALE)
    d.rounded_rectangle(s(284, 92, 300, 122), 8 * ss, fill=PALE)
    d.rounded_rectangle(s(344, 92, 360, 122), 8 * ss, fill=PALE)
    # карта
    d.rounded_rectangle(s(60, 260, 124, 302), 8 * ss, outline=PALE, width=6 * ss)
    _stroke(d, s(60, 276, 124, 276), 6 * ss, PALE)
    # точки
    d.ellipse(s(343, 273, 357, 287), fill=(255, 255, 255, 130))
    d.ellipse(s(35, 185, 45, 195), fill=(255, 255, 255, 130))

    if variant == "register":
        img = ImageOps.mirror(img)
        d = ImageDraw.Draw(img)
        # значок «вещь возвращена»
        d.ellipse(s(150, 250, 206, 306), fill=WHITE)
        _stroke(d, s(165, 279, 175, 289, 192, 268), 6 * ss, ACCENT)
    return img.resize((W, H), Image.LANCZOS)


# ============================ ПУСТЫЕ СОСТОЯНИЯ ============================
def empty_state(icon_name, extra=None):
    W, H, ss = 360, 260, 2
    img, d = _canvas(W, H, ss)
    s = lambda *v: [x * ss for x in v]  # noqa: E731
    soft1, soft2 = (91, 91, 214, 30), (91, 91, 214, 38)
    d.ellipse(s(70, 10, 290, 230), fill=soft1)
    d.ellipse(s(105, 45, 255, 195), fill=soft2)
    d.ellipse(s(40, 190, 62, 212), fill=(91, 91, 214, 60))
    d.ellipse(s(300, 40, 314, 54), fill=(91, 91, 214, 70))
    d.ellipse(s(318, 170, 328, 180), fill=(91, 91, 214, 50))
    glyph = render_icon(ICONS[icon_name], 100 * ss, ACCENT, stroke=1.7)
    img.alpha_composite(glyph, (int(130 * ss), int(70 * ss)))
    if extra == "x":
        _stroke(d, s(226, 70, 246, 90), 6 * ss, ACCENT)
        _stroke(d, s(246, 70, 226, 90), 6 * ss, ACCENT)
    return img.resize((W, H), Image.LANCZOS)


def build_all():
    build_icons()
    _save(auth_illustration("login"), "illustrations", "auth_login.png")
    _save(auth_illustration("register"), "illustrations", "auth_register.png")
    _save(empty_state("list"), "empty_states", "empty_no_items.png")
    _save(empty_state("search", "x"), "empty_states", "empty_no_results.png")
    _save(empty_state("chat"), "empty_states", "empty_no_messages.png")
    _save(empty_state("sparkles"), "empty_states", "empty_no_matches.png")
    print("Готово: картинки сохранены в assets/images/")


if __name__ == "__main__":
    build_all()
