"""Красивая графика, которую приложение рисует само (Pillow): градиентные «меш»-фоны,
баннер Dashboard, панель входа, логотип, аватар.

СВОЯ ФОТОГРАФИЯ ВМЕСТО ГРАДИЕНТА: положите файл в assets/images/backgrounds/ с именем
    auth_login.jpg      — фон экрана входа
    auth_register.jpg   — фон экрана регистрации
    dashboard_hero.jpg  — фон баннера на главной
(подойдут .jpg .jpeg .png .webp). Поверх фото автоматически ложится тёмно-синий слой,
чтобы текст оставался читаемым.
"""
from datetime import datetime
from functools import lru_cache

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

import config
from components.images import _tint
from services import i18n
from services.i18n import tr

WHITE = (255, 255, 255, 255)
SOFT = (232, 232, 251, 255)

# цвета углов: (верх-лево, верх-право, низ-лево, низ-право)
PALETTES = {
    "login":    ((59, 59, 201), (109, 74, 232), (41, 40, 150), (88, 60, 214)),
    "register": ((88, 60, 214), (59, 59, 201), (109, 74, 232), (41, 40, 150)),
    "hero":     ((79, 70, 229), (124, 58, 237), (59, 59, 201), (168, 55, 220)),
}
# световые пятна: (x, y, радиус — доля от большей стороны, цвет, прозрачность)
BLOBS = {
    "login":    [(0.85, 0.10, 0.30, (236, 72, 153), 190), (0.08, 0.92, 0.28, (56, 189, 248), 150),
                 (0.50, 0.50, 0.20, (168, 85, 247), 110)],
    "register": [(0.15, 0.10, 0.30, (56, 189, 248), 150), (0.92, 0.90, 0.28, (236, 72, 153), 190),
                 (0.50, 0.50, 0.20, (168, 85, 247), 110)],
    "hero":     [(0.92, 0.00, 0.16, (236, 72, 153), 200), (0.04, 1.00, 0.14, (56, 189, 248), 150),
                 (0.55, 0.50, 0.09, (251, 146, 60), 90)],
}

_BOLD = ["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
_REG = ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]


def _font(size, bold=False):
    for name in (_BOLD if bold else _REG):
        try:
            return ImageFont.truetype(name, int(size))
        except OSError:
            continue
    return ImageFont.load_default()


def _gradient(w, h, corners):
    g = Image.new("RGB", (2, 2))
    for xy, color in zip(((0, 0), (1, 0), (0, 1), (1, 1)), corners):
        g.putpixel(xy, color)
    return g.resize((w, h), Image.BILINEAR).convert("RGBA")


def _mesh(w, h, variant):
    base = _gradient(w, h, PALETTES[variant])
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    big = max(w, h)
    for fx, fy, fr, color, alpha in BLOBS[variant]:
        r = fr * big
        d.ellipse((fx * w - r, fy * h - r, fx * w + r, fy * h + r), fill=color + (alpha,))
    base.alpha_composite(layer.filter(ImageFilter.GaussianBlur(min(w, h) * 0.14)))
    return base


def _find_photo(stem):
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        path = config.BACKGROUNDS_DIR / f"{stem}{ext}"
        if path.exists():
            return path
    return None


def _background(stem, variant, w, h):
    photo = _find_photo(stem)
    if photo:
        try:
            im = ImageOps.fit(Image.open(photo).convert("RGB"), (w, h), Image.LANCZOS).convert("RGBA")
            im.alpha_composite(Image.new("RGBA", (w, h), (34, 30, 110, 150)))
            return im
        except OSError:
            pass
    return _mesh(w, h, variant)


def _rounded(img, radius):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius, fill=255)
    img.putalpha(mask)
    return img


def _chip(img, x, y, text, dot, ss):
    """Белая «таблетка» с мягкой тенью — как плавающее уведомление."""
    f = _font(14 * ss, True)
    tw = ImageDraw.Draw(img).textlength(text, font=f)
    w, h = int(tw + 54 * ss), 40 * ss
    x, y = x * ss, y * ss
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((x, y + 8 * ss, x + w, y + h + 8 * ss), h // 2,
                                             fill=(20, 10, 70, 110))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(10 * ss)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x, y, x + w, y + h), h // 2, fill=(255, 255, 255, 246))
    d.ellipse((x + 16 * ss, y + h / 2 - 5 * ss, x + 26 * ss, y + h / 2 + 5 * ss), fill=dot)
    try:
        d.text((x + 36 * ss, y + h / 2), text, font=f, fill=(26, 26, 31, 255), anchor="lm")
    except (ValueError, OSError):
        d.text((x + 36 * ss, y + 10 * ss), text, font=f, fill=(26, 26, 31, 255))


# ---------------------------------------------------------------- панель входа
def _panel_pil(variant, w, h, ss=2):
    W, H = w * ss, h * ss
    img = _background(f"auth_{variant}", variant, W, H)
    d = ImageDraw.Draw(img)
    d.ellipse((-120 * ss, -130 * ss, 190 * ss, 180 * ss), outline=(255, 255, 255, 38), width=2 * ss)
    d.ellipse((W - 95 * ss, H - 250 * ss, W + 175 * ss, H + 20 * ss), outline=(255, 255, 255, 30),
              width=2 * ss)

    glass = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glass).rounded_rectangle((30 * ss, 84 * ss, (w - 30) * ss, 440 * ss), 36 * ss,
                                            fill=(255, 255, 255, 34), outline=(255, 255, 255, 95),
                                            width=2 * ss)
    img.alpha_composite(glass)

    art = config.IMG_AUTH_LOGIN if variant == "login" else config.IMG_AUTH_REGISTER
    try:
        ill = Image.open(art).convert("RGBA").resize((400 * ss, 340 * ss), Image.LANCZOS)
        img.alpha_composite(ill, (30 * ss, 92 * ss))
    except OSError:
        pass

    green, indigo, pink = (34, 197, 94, 255), (91, 91, 214, 255), (236, 72, 153, 255)
    if variant == "login":
        _chip(img, 40, 395, tr("Ключи возвращены"), green, ss)
        _chip(img, 232, 58, tr("Совпадение 82%"), indigo, ss)
    else:
        _chip(img, 232, 395, tr("Вещь найдена"), green, ss)
        _chip(img, 36, 58, tr("Новое сообщение"), pink, ss)

    d = ImageDraw.Draw(img)
    big = _font(34 * ss, True)
    d.text((40 * ss, 486 * ss), tr("Потерял — найди."), font=big, fill=WHITE)
    d.text((40 * ss, 532 * ss), tr("Нашёл — верни."), font=big, fill=WHITE)
    small = _font(15 * ss)
    d.text((40 * ss, 596 * ss), tr("Платформа университета, где вещи"), font=small, fill=SOFT)
    d.text((40 * ss, 620 * ss), tr("возвращаются владельцам."), font=small, fill=SOFT)
    d.text((40 * ss, (h - 44) * ss), tr("FindIt  ·  для студентов"), font=_font(12 * ss), fill=(255, 255, 255, 150))
    return img


def auth_panel(variant, w=460, h=740):
    return _auth_panel(variant, w, h, i18n.get_lang())   # язык входит в ключ кэша


@lru_cache(maxsize=8)
def _auth_panel(variant, w, h, lang):
    return ctk.CTkImage(light_image=_panel_pil(variant, w, h), dark_image=_panel_pil(variant, w, h),
                        size=(w, h))


# ------------------------------------------------------------- баннер Dashboard
def greeting(name):
    hour = datetime.now().hour
    word = (tr("Доброй ночи") if hour < 5 else tr("Доброе утро") if hour < 12
            else tr("Добрый день") if hour < 18 else tr("Добрый вечер"))
    return f"{word}, {name}"


def today_caption():
    now = datetime.now()
    return f"{now.day} {i18n.month_name(now.month)} {now.year}"


def _hero_pil(w, h, caption, title, subtitle, ss=2):
    W, H = w * ss, h * ss
    img = _background("dashboard_hero", "hero", W, H)
    d = ImageDraw.Draw(img)
    for cx, cy, r, a in ((W - 90 * ss, 30 * ss, 130 * ss, 46), (W - 270 * ss, 150 * ss, 72 * ss, 40)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255, a), width=2 * ss)
    d.ellipse((W - 330 * ss, 26 * ss, W - 300 * ss, 56 * ss), fill=(255, 255, 255, 40))
    d.text((36 * ss, 26 * ss), caption.upper(), font=_font(12 * ss, True), fill=(255, 255, 255, 170))
    d.text((36 * ss, 46 * ss), title, font=_font(32 * ss, True), fill=WHITE)
    d.text((36 * ss, 100 * ss), subtitle, font=_font(15 * ss), fill=SOFT)
    return _rounded(img, 20 * ss)


@lru_cache(maxsize=16)
def hero_image(w, h, caption, title, subtitle):
    img = _hero_pil(w, h, caption, title, subtitle)
    return ctk.CTkImage(light_image=img, dark_image=img, size=(w, h))


# --------------------------------------------------------- логотип и аватар
@lru_cache(maxsize=8)
def logo_tile(size=34):
    ss = 4
    S = size * ss
    img = _rounded(_gradient(S, S, ((91, 91, 214), (139, 92, 246), (70, 70, 200), (168, 85, 247))), 10 * ss)
    try:
        icon = Image.open(config.ICONS_DIR / "search.png").resize((int(S * 0.56),) * 2, Image.LANCZOS)
        icon = _tint(icon, "#FFFFFF")
        o = (S - icon.width) // 2
        img.alpha_composite(icon, (o, o))
    except OSError:
        pass
    return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))


@lru_cache(maxsize=32)
def avatar(letter, size=36):
    ss = 4
    S = size * ss
    img = _gradient(S, S, ((91, 91, 214), (168, 85, 247), (70, 70, 200), (236, 72, 153)))
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, S - 1, S - 1), fill=255)
    img.putalpha(mask)
    d = ImageDraw.Draw(img)
    f = _font(S * 0.46, True)
    try:
        d.text((S / 2, S / 2), letter, font=f, fill=WHITE, anchor="mm")
    except (ValueError, OSError):
        d.text((S * 0.3, S * 0.25), letter, font=f, fill=WHITE)
    return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))


@lru_cache(maxsize=64)
def _photo_avatar(path, size):
    ss = 3
    S = size * ss
    try:
        img = ImageOps.fit(Image.open(config.media_path(path)).convert("RGB"), (S, S), Image.LANCZOS)
    except OSError:
        return None
    img = img.convert("RGBA")
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, S - 1, S - 1), fill=255)
    img.putalpha(mask)
    return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))


def user_avatar(user, size=36):
    """Круглый аватар: фото пользователя или градиент с первой буквой имени."""
    if getattr(user, "avatar_path", None):
        img = _photo_avatar(user.avatar_path, size)
        if img:
            return img
    return avatar((user.name.strip()[:1] or "?").upper(), size)
