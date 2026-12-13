from io import BytesIO

import pytest
from fastapi import HTTPException
from httpx import AsyncClient
from PIL import Image

from core import cfg
from photos import LIMIT, prepare


def sample(color: str = "white") -> bytes:
    buf = BytesIO()
    ex = Image.Exif()
    ex[274] = 6
    ex[270] = "private"
    Image.new("RGB", (90, 160), color).save(buf, "JPEG", exif=ex)
    return buf.getvalue()


def test_orientation() -> None:
    photo = prepare(sample(), "test.jpg")
    im = Image.open(BytesIO(photo.original))
    assert im.size == (160, 90) and not im.getexif()
    with pytest.raises(HTTPException):
        prepare(sample(), "fake.png")


async def test_flow(client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cfg, "demo_limit", 1)
    sid = "abcdefghijklmnop"
    headers = {"X-Session-ID": sid}
    data = {"session_id": sid, "kind": "academic_drawing"}
    for file, code in [
        (b"no", 415),
        (b"x" * (LIMIT + 1), 413),
        (sample("black"), 200),
        (sample("black"), 200),
        (sample(), 429),
    ]:
        r = await client.post("analyze", data=data, files={"image": ("x.jpg", file)})
        assert r.status_code == code
        if code == 200:
            result = r.json()
            assert result["quality_warning"] and result["demo"]
            url = "analyses/" + result["id"]
            assert (await client.get(url, headers={"X-Session-ID": sid[::-1]})).status_code == 404
            assert (await client.get(url + "/photo", headers=headers)).status_code == 200
            assert (await client.post(url + "/save", headers=headers)).json()["saved"]
    assert len((await client.get("me/progress", headers=headers)).json()["history"]) == 1


async def test_mail(client: AsyncClient) -> None:
    assert (await client.get("health")).json()["ok"]
    for email, code in [("bad", 422), ("user@example.org", 200), ("User@example.org", 200)]:
        assert (
            await client.post("waitlist", json={"email": email, "role": "student"})
        ).status_code == code
