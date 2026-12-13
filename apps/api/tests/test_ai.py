from io import BytesIO
from unittest.mock import AsyncMock

import pytest
from PIL import Image

import ai
from core import cfg, sessions
from mentor import demo
from photos import prepare


async def test_repair_and_safe_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    buf = BytesIO()
    Image.new("RGB", (100, 100), "white").save(buf, "JPEG")
    image = prepare(buf.getvalue(), "a.jpg")
    valid = demo(image, "composition", "en").model_dump_json()
    monkeypatch.setattr(cfg, "mock_ai", False)
    monkeypatch.setattr(cfg, "gemini_api_key", "test")
    monkeypatch.setattr(ai, "embed", AsyncMock(return_value=[0.0] * 768))
    monkeypatch.setattr(ai, "nearest", AsyncMock(return_value=[]))
    fn = AsyncMock(side_effect=["{}", valid, "bad", "bad"])
    monkeypatch.setattr(ai, "generate", fn)
    async with sessions() as db:
        assert not (await ai.assess(db, image, "composition", "en", ""))["demo"]
        assert (await ai.assess(db, image, "composition", "en", ""))["fallback"]
        assert fn.await_count == 4
