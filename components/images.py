"""Загрузка картинок: иконки (с перекраской под тему), иллюстрации, фото вещей."""
from functools import lru_cache

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageOps

import config


def _tint(img, color):
    """Закрасить чёрную иконку нужным цветом, сохранив прозрачность."""
    img = img.convert("RGBA")
    solid = Image.new("RGBA", img.size, color)
    solid.putalpha(img.getchannel("A"))
    return solid


@lru_cache(maxsize=None)
def get_icon(name, color, size=20):
    """Иконка из assets/images/icons/<name>.png. color = пара (светлая, тёмная)."""
    try:
        base = Image.open(config.ICONS_DIR / f"{name}.png")
    except OSError:
        return None
    return ctk.CTkImage(light_image=_tint(base, color[0]),
                        dark_image=_tint(base, color[1]), size=(size, size))


@lru_cache(maxsize=None)
def get_picture(path, size):
    """Иллюстрация целиком, без искажения пропорций (size подбирайте по пропорциям файла)."""
    try:
        img = Image.open(path).convert("RGBA")
    except OSError:
        return None
    return ctk.CTkImage(light_image=img, dark_image=img, size=size)


def _round_top(img, radius):
    """Скруглить только верхние углы картинки (для карточек)."""
    w, h = img.size
    mask = Image.new("L", (w, h + radius), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h + radius - 1), radius, fill=255)
    img = img.convert("RGBA")
    img.putalpha(mask.crop((0, 0, w, h)))
    return img


def _round_all(img, radius):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius, fill=255)
    img = img.convert("RGBA")
    img.putalpha(mask)
    return img


def get_photo(rel_path, size, radius=13, all_corners=False):
    """Фото вещи, обрезанное под размер (без растягивания). None, если файла нет."""
    if not rel_path:
        return None
    try:
        img = Image.open(config.media_path(rel_path)).convert("RGB")
    except OSError:
        return None
    img = ImageOps.fit(img, (size[0] * 2, size[1] * 2))
    img = _round_all(img, radius * 2) if all_corners else _round_top(img, radius * 2)
    return ctk.CTkImage(light_image=img, dark_image=img, size=size)


def get_thumb(rel_path, max_size=(280, 280), radius=12):
    """Картинка целиком (для чата): сохраняет пропорции, не больше max_size."""
    if not rel_path:
        return None
    try:
        img = Image.open(config.media_path(rel_path)).convert("RGB")
    except OSError:
        return None
    img.thumbnail((max_size[0] * 2, max_size[1] * 2))
    k = min(max_size[0] / img.width, max_size[1] / img.height, 1.0)
    size = (max(1, round(img.width * k)), max(1, round(img.height * k)))
    return ctk.CTkImage(light_image=_round_all(img, radius * 2), dark_image=_round_all(img, radius * 2),
                        size=size)


def photo_placeholder(size, radius=13, all_corners=False):
    """Серая заглушка с иконкой, если у объявления нет фото."""
    w, h = size[0] * 2, size[1] * 2
    pair = []
    for i in (0, 1):  # 0 = светлая тема, 1 = тёмная
        base = Image.new("RGBA", (w, h), config.COLORS["surface_alt"][i])
        bg = _round_all(base, radius * 2) if all_corners else _round_top(base, radius * 2)
        try:
            icon = Image.open(config.ICONS_DIR / "image.png").resize((72, 72), Image.LANCZOS)
            icon = _tint(icon, config.COLORS["muted"][i])
            bg.alpha_composite(icon, ((w - 72) // 2, (h - 72) // 2))
        except OSError:
            pass
        pair.append(bg)
    return ctk.CTkImage(light_image=pair[0], dark_image=pair[1], size=size)
