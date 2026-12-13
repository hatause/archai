from datetime import timedelta
from io import BytesIO

from httpx import AsyncClient
from PIL import Image
from sqlalchemy import select

from core import Analysis, Login, Member, now, sessions

H = {"X-Arch-Client": "web"}
creds = {"email": "user@example.org", "password": "correct horse test six"}


async def test_sessions(client: AsyncClient) -> None:
    assert (
        await client.post("account/register", json={**creds, "role": "student"})
    ).status_code == 403
    client.headers.update(H)
    invalid = await client.post("account/register", json=creds)
    assert invalid.status_code == 422 and creds["password"] not in invalid.text
    response = await client.post("account/register", json={**creds, "role": "student"})
    assert response.status_code == 200 and "HttpOnly" in response.headers["set-cookie"]
    buf = BytesIO()
    Image.new("RGB", (88, 100), "grey").save(buf, "JPEG")
    sid = "a" * 30
    a = await client.post(
        "analyze",
        data={"session_id": sid, "kind": "technical_drawing"},
        files={"image": ("x.jpg", buf.getvalue())},
    )
    assert a.status_code == 200
    async with sessions() as db:
        user = (await db.scalars(select(Member))).one()
        assert user.password_hash.startswith("$argon2id")
        assert (await db.scalars(select(Login))).one().digest != client.cookies["arch_login"]
    url = "analyses/" + a.json()["id"]
    await client.post("account/logout")
    assert (await client.get(url, headers={"X-Session-ID": sid})).status_code == 404
    assert (await client.get(url, headers={"X-Session-ID": "acct:" + user.id})).status_code == 403
    assert (
        await client.post("account/login", json={**creds, "password": "bad"})
    ).status_code == 401
    assert (await client.post("account/login", json=creds)).status_code == 200
    assert (await client.get(url, headers={"X-Session-ID": "b" * 30})).status_code == 200
    assert (await client.get(url + "/photo", headers={"X-Session-ID": "b" * 30})).status_code == 200


async def test_pilot(client: AsyncClient) -> None:
    client.headers.update(H)
    await client.post("account/register", json={**creds, "role": "teacher"})
    group = {"name": "Atelier", "kind": "technical_drawing"}
    assert (await client.post("account/groups", json=group)).status_code == 200
    teacher = client.cookies["arch_login"]
    code = (await client.get("account/me")).json()["groups"][0]["code"]
    client.cookies.clear()
    await client.post(
        "account/register", json={**creds, "role": "student", "email": "new@example.org"}
    )
    assert (await client.post("account/groups", json=group)).status_code == 403
    assert (
        await client.post("account/join", json={"code": code, "consent": False})
    ).status_code == 422
    assert (
        await client.post("account/join", json={"code": code, "consent": True})
    ).status_code == 200
    async with sessions() as db:
        user = (await db.scalars(select(Member).where(Member.role == "student"))).one()
        for i, (score, mode, kind) in enumerate(
            [
                (10, "before", "technical_drawing"),
                (50, "live", "technical_drawing"),
                (98, "demo", "technical_drawing"),
                (84, "live", "composition"),
                (91, "sample", "technical_drawing"),
                (77, "live", "technical_drawing"),
                (80, "again", "technical_drawing"),
            ]
        ):
            db.add(
                Analysis(
                    session="acct:" + user.id,
                    key=f"v:{kind}:{5 if mode == 'again' else i}:a",
                    kind=kind,
                    created=now() + timedelta(hours=-1 if mode == "before" else i),
                    result={
                        "overall_score": score,
                        "demo": mode == "demo",
                        "sample": mode == "sample",
                    },
                )
            )
        await db.commit()
    student = client.cookies["arch_login"]
    client.cookies.clear()
    client.cookies.set("arch_login", teacher)
    response = await client.get("account/me")
    g = response.json()["groups"][0]
    assert "new@example.org" not in response.text and g["mean_delta"] == 27 and g["paired"] == 1
    assert g["records"][0]["count"] == 2
    client.cookies.set("arch_login", student)
    assert (await client.post(f"account/groups/{code}/leave")).status_code == 200
    client.cookies.set("arch_login", teacher)
    assert not (await client.get("account/me")).json()["groups"][0]["records"]
