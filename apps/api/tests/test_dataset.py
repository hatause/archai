from io import BytesIO
from pathlib import Path

import pytest
from httpx import AsyncClient
from PIL import Image

import dataset
from ai import nearest
from core import sessions


async def test_index(client: AsyncClient) -> None:
    assert (await dataset.index())["total"] >= 15
    assert (await dataset.index())["updated"] == 0
    async with sessions() as db:
        assert {r.score for r in await nearest(db, "axonometry", [1.0] * 768, "")} == {50, 80, 100}


async def test_admin(client: AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(dataset, "DATA", tmp_path)
    monkeypatch.setattr(dataset, "QUEUE", tmp_path / "queue.json")
    dataset.dump(tmp_path / "metadata.json", [])
    rows = [
        dataset.Candidate(
            title="test", source_url="https://example.org", kind="composition", confidence=0.4
        )
        for _ in range(2)
    ]
    dataset.store(rows)
    assert (await client.get("admin/candidates")).status_code == 401
    client.headers["Authorization"] = "Bearer test-token"
    url = "admin/candidates/" + rows[0].id
    assert (await client.post(url + "/permission")).json()["status"] == "permission"
    data = {"kind": "composition", "score": "80", "teacher_notes": "example", "license": "unknown"}
    assert (await client.post(url + "/approve", data=data)).status_code == 422
    buf = BytesIO()
    Image.new("RGB", (100, 100), "yellow").save(buf, "JPEG")
    data["consent"] = "true"
    assert (
        await client.post(
            url + "/approve", data=data, files={"image": ("test.jpg", buf.getvalue())}
        )
    ).json()["status"] == "approved"
    assert (await client.post(f"admin/candidates/{rows[1].id}/reject")).json()[
        "status"
    ] == "rejected"
    assert len((await client.get("dataset/showcase")).json()) == 1
