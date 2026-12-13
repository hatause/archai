"""Opt-in portfolios, revocable sessions and pilot groups."""

import sqlalchemy as sa
from alembic import op

revision = "002"
down_revision = "001"


def upgrade() -> None:
    op.create_table(
        "members",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("email", sa.String(320), nullable=False, unique=True),
        sa.Column("password_hash", sa.String, nullable=False),
        sa.Column("role", sa.String, nullable=False),
    )
    op.create_table(
        "logins",
        sa.Column("digest", sa.String, primary_key=True),
        sa.Column(
            "member",
            sa.String,
            sa.ForeignKey("members.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("expires", sa.DateTime, nullable=False),
    )
    op.create_table(
        "cohorts",
        sa.Column("code", sa.String, primary_key=True),
        sa.Column(
            "owner",
            sa.String,
            sa.ForeignKey("members.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("name", sa.String, nullable=False),
        sa.Column("kind", sa.String, nullable=False),
    )
    op.create_table(
        "enrollments",
        sa.Column(
            "member", sa.String, sa.ForeignKey("members.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column(
            "code", sa.String, sa.ForeignKey("cohorts.code", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("joined", sa.DateTime, nullable=False),
        sa.Column("alias", sa.String, nullable=False),
    )


def downgrade() -> None:
    for name in ["enrollments", "cohorts", "logins", "members"]:
        op.drop_table(name)
