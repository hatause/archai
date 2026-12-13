"""Create the twelve original diagrams. Run only to regenerate bundled examples."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from core import DATA
from photos import prepare


def draw(group: int, level: int) -> Image.Image:
    im = Image.new("RGB", (1100, 820), "#e8e5dc")
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(
        "consola.ttf" if Path("C:/Windows").exists() else "DejaVuSans.ttf", 20
    )
    d.text(
        (40, 760), f"ПЛЕЙСХОЛДЕР    /    0{group + 1}    •    {level}", font=font, fill="#555550"
    )
    ink = "#292b2c"
    k = 100 - level

    def line(a: tuple[int, int], b: tuple[int, int], w: int = 2, c: str = ink) -> None:
        d.line([a, b], fill=c, width=w)

    for i in range(40, 1100, 60):
        line((i, 40), (i, 730), 1, "#d5d2c9")
    for i in range(40, 730, 60):
        line((40, i), (1060, i), 1, "#d5d2c9")
    if group == 3:
        for j in range(3):
            for a in range(20):
                x = 120 + j * 300 + a * 6
                y = 200 + j * k + a * 6
                d.rectangle((x, y, x + 290 - 12 * a, y + 290 - 12 * a), outline=ink, width=3)
            d.ellipse((100 + j * 300, 100 + j * k, 300 + j * 300, 300 + j * k), fill=ink)
    elif group == 1:
        for i in range(5):
            x = 140 + i * 200
            line((x, 120), (x, 680), 1)
            d.ellipse((x - 17, 670, x + 17, 704), outline=ink, width=2)
            d.text((x - 5, 675), str(i + 1), font=font, fill=ink)
            if i < 4:
                d.rectangle((x, 220, x + 200, 560), outline=ink, width=8)
                d.rectangle((x + 40, 280 + i * k, x + 160, 474), outline=ink, width=3)
                for j in range(10):
                    line((x + 40, 280 + i * k + j * 8), (x + 160, 280 + i * k + j * 8), 1)
        line((90, 160), (990, 160))
        d.text((490, 130), "30 000", font=font, fill=ink)
    else:

        def box(x: int, y: int, w: int, h: int, z: int) -> None:
            a = (x, y)
            b = (x + w, y - w // 2 + k)
            c = (x - z, y - z // 2)
            e = (x + w - z, y - (w + z) // 2)
            for u, v in [(a, b), (a, c), (c, e), (b, e)]:
                line(u, v, 3)
                line(u, (u[0], u[1] + h), 3)
                line((u[0], u[1] + h), (v[0], v[1] + h), 1)
            for j in range(0, z, 4):
                line((x - j, y - j // 2), (x - j, y - j // 2 + h), 2)
            for j in range(0, w, 9):
                line((x + j, y - j // 2 + j * k // w), (x + j, y - j // 2 + j * k // w + h), 1)

        if group == 2:
            box(420, 550, 510, 100, 270)
            box(440, 320, 240, 220, 160)
            box(620, 270, 230, 140, 140)
            for i in range(10):
                box(320 + i * 13, 590 - i * 15, 20, 12, 65)
        else:
            box(425, 370, 255, 260, 220)
            d.ellipse((570 + k, 400, 850 + k, 680), fill="#e8e5dc", outline=ink, width=3)
            for i in range(70):
                d.arc(
                    (571 + k + i * 2, 401 + i * 2, 849 + k - i * 2, 679 - i * 2),
                    40 + i * 2,
                    185,
                    fill=ink,
                    width=1,
                )
            for j in range(0, 240, 3):
                line((700 + j, 185), (700 + j, 400), 1, "#565656" if j < 130 else "#bdbbb1")
            d.ellipse((700, 120, 940, 250), fill="#e8e5dc", outline=ink, width=3)
    return im


if __name__ == "__main__":
    meta = []
    for i, kind in enumerate(
        ["academic_drawing", "technical_drawing", "axonometry", "composition", "model_photo"]
    ):
        for level, note in [
            (100, "Оси согласованы, контур читается, силуэт уравновешен."),
            (80, "Проверь наклон дальних рёбер и интервалы."),
            (50, "Сначала выстрой общие пропорции и оси."),
        ]:
            path = DATA / "items" / kind / str(level) / "study.jpg"
            path.parent.mkdir(exist_ok=True, parents=True)
            if i == 4:
                path.write_bytes(
                    (DATA / "items/axonometry" / str(level) / "study.jpg").read_bytes()
                )
            else:
                draw(i, level).save(path, quality=90)
            meta.append(
                dict(
                    id=f"study-{i}-{level}",
                    kind=kind,
                    score=level,
                    path=path.relative_to(DATA).as_posix(),
                    university="",
                    author="ArchMentor AI",
                    source_url="",
                    license="CC0",
                    consent=False,
                    teacher_notes=note,
                    added_at="2026-12-13",
                    phash=prepare(path.read_bytes(), path.name).phash,
                    placeholder=True,
                )
            )
    (DATA / "metadata.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf8"
    )
