from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import imagehash
from fastapi import HTTPException
from PIL import Image, ImageOps, ImageStat
from pillow_heif import register_heif_opener

register_heif_opener()
LIMIT = 10 * 1024 * 1024


@dataclass
class Photo:
    original: bytes
    small: bytes
    phash: str
    dark: bool
    digest: str


def jpeg(im: Image.Image) -> bytes:
    out = BytesIO()
    im.info.clear()
    im.save(out, "JPEG", quality=92)
    return out.getvalue()


def prepare(raw: bytes, name: str) -> Photo:
    if len(raw) > LIMIT:
        raise HTTPException(413, "Фото больше 10 МБ")
    try:
        with Image.open(BytesIO(raw), formats=["JPEG", "PNG", "WEBP", "HEIF"]) as source:
            if (
                Path(name).suffix.lower()
                not in {
                    "JPEG": [".jpeg", ".jpg"],
                    "PNG": [".png"],
                    "WEBP": [".webp"],
                    "HEIF": [".heic", ".heif"],
                }[str(source.format)]
            ):
                raise HTTPException(415, "Расширение не соответствует содержимому")
            if source.width * source.height > 25_000_000:
                raise HTTPException(413, "Превышен лимит 25 Мп")
            if min(source.size) < 32:
                raise HTTPException(422, "Слишком маленькое фото")
            im = ImageOps.exif_transpose(source).convert("RGB")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(415, "Нужен исправный JPEG, PNG, WebP или HEIC") from None
    original = jpeg(im)
    im.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
    small = jpeg(im)
    return Photo(
        original,
        small,
        str(imagehash.phash(im)),
        ImageStat.Stat(im.convert("L")).mean[0] < 52,
        sha256(small).hexdigest(),
    )
