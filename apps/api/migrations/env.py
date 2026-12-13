import asyncio

from alembic import context
from sqlalchemy.engine import Connection

from core import Base, engine


def migrate(conn: Connection) -> None:
    context.configure(connection=conn, target_metadata=Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


async def run() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(migrate)
    await engine.dispose()


asyncio.run(run())
