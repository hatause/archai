from io import BytesIO

from PIL import Image, ImageDraw

from mentor import demo
from photos import prepare
from schemas import Annotation, Point
from vision import delta, detect


def test_generated_geometry() -> None:
    canvas = Image.new("RGB", (1000, 700), "white")
    d = ImageDraw.Draw(canvas)
    d.ellipse((300, 270, 700, 470), outline="black", width=3)
    d.line((90, 90, 740, 145), fill="#555555", width=3)
    d.rectangle((730, 380, 930, 535), fill="#ff681a")
    buf = BytesIO()
    canvas.save(buf, "PNG")
    photo = prepare(buf.getvalue(), "photo.png")
    scene = detect(photo)
    oval = next(a for a in scene.anchors if a.id.startswith("E"))
    assert abs(oval.geometry.points[0].x * 1000 - 500) < 4
    assert abs(oval.geometry.points[0].y * 700 - 370) < 4
    assert abs(oval.geometry.rx * 1000 - 200) < 5 and abs(oval.geometry.ry * 700 - 100) < 5
    line = next(a for a in scene.anchors if abs(a.angle - 4.84) < 0.5)
    box = next(a for a in scene.anchors if a.id.startswith("B"))
    assert abs(box.geometry.points[0].x - 0.73) < 0.01
    result = demo(photo, "academic_drawing", "ru")
    issue = result.issues[0]
    issue.category = "ellipses"
    issue.anchor_id = "wrong"
    issue.annotation = Annotation(type="ellipse", points=[Point(x=0.51, y=0.535)], rx=0.2, ry=0.14)
    result.issues = [issue]
    assert scene.bind(result)[0].anchor_id == oval.id
    assert issue.annotation == oval.geometry
    issue.category = "perspective"
    issue.annotation = line.geometry
    assert scene.bind(result)
    issue.annotation = Annotation(type="line", points=[Point(x=0.4, y=0.7), Point(x=0.45, y=0.99)])
    assert not scene.bind(result)
    assert issue.anchor_id is None
    assert delta(89, -89) == 2


def test_no_geometry_for_blank_or_dark() -> None:
    for color in ("white", "black"):
        buf = BytesIO()
        Image.new("RGB", (600, 800), color).save(buf, "JPEG")
        assert not detect(prepare(buf.getvalue(), "x.jpg")).anchors


def test_modules_and_table_edge() -> None:
    canvas = Image.new("RGB", (1000, 800), "white")
    d = ImageDraw.Draw(canvas)
    d.rectangle((0, 0, 58, 799), fill="#181818")
    for x in (150, 520):
        for y in (70, 430):
            if x == 520 and y == 430:
                d.rectangle((x, y, x + 210, y + 210), outline="#333333", width=2)
            else:
                d.ellipse((x, y, x + 210, y + 210), fill="#333333")
    buf = BytesIO()
    canvas.save(buf, "PNG")
    scene = detect(prepare(buf.getvalue(), "paper.png"))
    assert [a.id for a in scene.anchors if a.id.startswith("M")] == [
        "M_row1_col1",
        "M_row1_col2",
        "M_row2_col1",
        "M_row2_col2",
    ]
    assert not any(
        a.geometry.type == "line" and max(p.x for p in a.geometry.points) < 0.07
        for a in scene.anchors
    )
