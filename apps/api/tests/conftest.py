import os
import tempfile
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

temp = tempfile.TemporaryDirectory()
os.environ.update(
    MOCK_AI="true",
    DATABASE_URL="sqlite+aiosqlite:///" + Path(temp.name, "test.db").as_posix(),
    ADMIN_TOKEN="test-token",
)


@pytest.fixture
async def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[AsyncClient]:
    import main
    from core import Base, engine

    monkeypatch.setattr(main, "MEDIA", tmp_path)
    main.rates.clear()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncClient(
        transport=ASGITransport(app=main.app), base_url="http://test/api/v1/"
    ) as c:
        yield c
    await engine.dispose()
