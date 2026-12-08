"""Безопасная загрузка изображений: проверка типа, размера и содержимого.
Файл не копируется «как есть»: он открывается Pillow, перекодируется в JPEG
и сохраняется под случайным именем (так отсекаются поддельные файлы и метаданные)."""
import os
import secrets

from PIL import Image, ImageOps

import config
from services.i18n import tr

ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 40_000_000


def save_image(src_path, subdir="items", max_side=1600):
    """Проверяет и сохраняет картинку. Возвращает относительный путь вида 'uploads/items/xxx.jpg'.
    При проблеме бросает ValueError с понятным текстом."""
    ext = os.path.splitext(src_path)[1].lower()
    if ext not in ALLOWED_EXT:
        raise ValueError(tr("Допустимые форматы фото: JPG, PNG, WEBP"))
    try:
        if os.path.getsize(src_path) > MAX_BYTES:
            raise ValueError(tr("Файл слишком большой (максимум 10 МБ)"))
        with Image.open(src_path) as probe:
            probe.verify()
        with Image.open(src_path) as im:
            if im.format not in ALLOWED_FORMATS:
                raise ValueError(tr("Это не изображение допустимого формата"))
            if im.width * im.height > MAX_PIXELS:
                raise ValueError(tr("Изображение слишком большое по размеру"))
            im = ImageOps.exif_transpose(im)
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                bg = Image.new("RGB", im.size, (255, 255, 255))
                bg.paste(im, mask=im.getchannel("A"))
                im = bg
            else:
                im = im.convert("RGB")
            im.thumbnail((max_side, max_side))
            folder = config.UPLOADS_DIR / subdir
            folder.mkdir(parents=True, exist_ok=True)
            name = secrets.token_hex(12) + ".jpg"
            im.save(folder / name, "JPEG", quality=88)
    except ValueError:
        raise
    except Exception:
        raise ValueError(tr("Файл повреждён или не является изображением"))
    return f"uploads/{subdir}/{name}"


def delete_image(rel_path):
    """Удалить файл, только если он лежит внутри папки uploads."""
    if not rel_path:
        return
    try:
        target = config.media_path(rel_path).resolve()
        if config.UPLOADS_DIR.resolve() in target.parents and target.is_file():
            target.unlink()
    except OSError:
        pass
