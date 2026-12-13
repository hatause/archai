import cv2 as cv
import numpy as np
from httpx import AsyncClient, Response

from photos import prepare
from sheets import correct, register


def sheet(seed: int = 30, edit: bool = False) -> bytes:
    img = np.full((850, 720, 3), 35, np.uint8)
    quad = np.array([[90, 65], [610, 120], [660, 782], [55, 752]], np.int32)
    cv.fillConvexPoly(img, quad, (235, 235, 235))
    rng = np.random.default_rng(seed)
    for x, y, r in rng.integers([145, 176, 4], [580, 672, 19], (120, 3)):
        cv.circle(img, (int(x), int(y)), int(r), (32, 32, 32), 2)
    if edit:
        cv.line(img, (140, 220), (500, 600), (30, 30, 30), 7)
    return cv.imencode(".jpg", img)[1].tobytes()


def test_projective_sheet() -> None:
    orig = prepare(sheet(), "page.jpg")
    fixed, mode = correct(orig)
    assert mode == "perspective" and fixed.original == orig.original
    assert correct(orig, False) == (orig, "off")
    img = cv.imdecode(np.frombuffer(fixed.small, np.uint8), 0)
    assert img is not None
    assert img[13:-13, 13:-13].mean() > 185
    # Straight margins all around the transformed sheet.
    for side in [img[13, 13:-13], img[-14, 13:-13], img[13:-13, 13], img[13:-13, -14]]:
        assert side.min() > 180
    assert register(sheet(), sheet())[1]
    assert register(sheet(), sheet(77))[0] is None
    assert (
        correct(
            prepare(cv.imencode(".jpg", np.full((500, 500), 20, np.uint8))[1].tobytes(), "dark.jpg")
        )[1]
        == "unchanged"
    )


async def test_recheck(client: AsyncClient) -> None:
    sid = "test-owner-12345678"
    headers = {"X-Session-ID": sid}

    async def post(
        raw: bytes, parent: str = "", owner: str = sid, kind: str = "technical_drawing"
    ) -> Response:
        return await client.post(
            "analyze",
            files={"image": ("photo.jpg", raw)},
            data={"session_id": owner, "previous_id": parent, "kind": kind},
        )

    first = (await post(sheet())).json()
    parent = first["id"]
    other = "different-123456789"
    assert (await post(sheet(), parent)).status_code == 409
    changed = sheet(edit=True)
    assert (await post(changed, parent, other)).status_code == 404
    assert (await post(changed, parent, kind="composition")).status_code == 422
    second = (await post(changed, parent)).json()
    assert second["comparison"] == {"previous_id": parent, "match": "registered", "findings": []}
    assert (await post(changed, parent)).json()["id"] == second["id"]
    url = second["image_url"].removeprefix("/api/v1/")
    assert (await client.get(url + "?view=registered", headers=headers)).status_code == 200
    assert (
        await client.get(url + "?view=registered", headers={"X-Session-ID": other})
    ).status_code == 404
    assert (await client.get(url + "?view=original", headers=headers)).content != (
        await client.get(url, headers=headers)
    ).content
    assert (await post(changed, owner=other)).json()["comparison"] is None
    photo = cv.imdecode(np.frombuffer(sheet(), np.uint8), cv.IMREAD_COLOR)
    assert photo is not None
    retake = cv.imencode(".jpg", photo, [cv.IMWRITE_JPEG_QUALITY, 94])[1].tobytes()
    again = (await post(retake, parent)).json()
    assert again["comparison"]["match"] == "recapture"
    latest = (await client.get("me/progress", headers=headers)).json()["history"][-1]
    assert latest["recapture"] and latest["skills"] == {}
    assert (await client.get("me/progress", headers=headers)).json()["history"][-1][
        "previous_id"
    ] == parent
