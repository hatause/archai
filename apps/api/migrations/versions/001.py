import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

revision = "001"
down_revision = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table(
        "analyses",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("session", sa.String, index=True, nullable=False),
        sa.Column("kind", sa.String, nullable=False),
        sa.Column("key", sa.String, index=True, nullable=False),
        sa.Column("created", sa.DateTime, index=True, nullable=False),
        sa.Column("result", sa.JSON, nullable=False),
        sa.Column("saved", sa.Boolean, nullable=False),
    )
    op.create_table(
        "waitlist",
        sa.Column("email", sa.String(320), primary_key=True),
        sa.Column("role", sa.String, nullable=False),
        sa.Column("created", sa.DateTime, nullable=False),
    )
    op.create_table(
        "items",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("kind", sa.String, index=True, nullable=False),
        sa.Column("score", sa.Integer, nullable=False),
        sa.Column("phash", sa.String, nullable=False),
        sa.Column("fingerprint", sa.String, nullable=False),
        sa.Column("info", sa.JSON, nullable=False),
        sa.Column("embedding", sa.JSON().with_variant(Vector(768), "postgresql"), nullable=False),
    )


def downgrade() -> None:
    for table in ("items", "waitlist", "analyses"):
        op.drop_table(table)
