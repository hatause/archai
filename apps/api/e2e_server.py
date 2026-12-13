"""Start an isolated mock API for the browser suite."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory


def serve() -> None:
    import asyncio
    import shutil

    import uvicorn
    from PIL import Image

    with TemporaryDirectory() as folder:
        root = Path(folder)
        os.environ.update(
            MOCK_AI="true",
            DATABASE_URL="sqlite+aiosqlite:///" + (root / "tests.db").as_posix(),
            ADMIN_TOKEN="e2e-only",
        )
        import dataset
        import main
        from core import Base, engine

        dataset.ROOT = root
        main.MEDIA = root / "uploads"
        dataset.QUEUE = root / "queue.json"
        dataset.DATA = root / "dataset"
        shutil.copytree(
            Path("../../dataset/items"),
            dataset.DATA / "items",
            ignore=shutil.ignore_patterns("*.local.*"),
        )
        shutil.copyfile("../../dataset/metadata.json", dataset.DATA / "metadata.json")
        for i in (1, 2):
            Image.new("RGB", (120, 120), "blue").save(root / f"{i}.jpg")
        dataset.store(dataset.local_candidates())

        async def setup() -> None:
            async with engine.begin() as db:
                await db.run_sync(Base.metadata.create_all)
            await dataset.index()
            await engine.dispose()

        asyncio.run(setup())
        uvicorn.run(main.app, host="127.0.0.1", port=8123)


if __name__ == "__main__":
    serve()
