from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import structlog
from pgvector.sqlalchemy import Vector
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import JSON, DateTime, ForeignKey, String
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "dataset"
MEDIA = Path("runtime")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    database_url: str = "sqlite+aiosqlite:///arch.db"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-4-hydrogen"
    embed_model: str = "gemini-embedding-2"
    mock_ai: bool = False
    secure_cookies: bool = False
    admin_token: str = ""
    upload_ttl_hours: int = 24
    weekly_limit: int = 3
    demo_limit: int = 80
    cors_origin: str = "http://localhost:3000"

    @property
    def demo(self) -> bool:
        return self.mock_ai or not self.gemini_api_key


cfg = Settings()
engine = create_async_engine(cfg.database_url)
sessions = async_sessionmaker(engine, expire_on_commit=False)
structlog.configure(
    processors=[structlog.processors.TimeStamper(fmt="iso"), structlog.processors.JSONRenderer()]
)
log = structlog.get_logger()


def now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def uid() -> str:
    return uuid4().hex


class Base(DeclarativeBase):
    pass


class Analysis(Base):
    __tablename__ = "analyses"
    id: Mapped[str] = mapped_column(primary_key=True, default=uid)
    session: Mapped[str] = mapped_column(index=True)
    kind: Mapped[str]
    key: Mapped[str] = mapped_column(index=True)
    created: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)
    result: Mapped[dict[str, Any]] = mapped_column(JSON)
    saved: Mapped[bool] = mapped_column(default=False)


class Signup(Base):
    __tablename__ = "waitlist"
    email: Mapped[str] = mapped_column(String(320), primary_key=True)
    role: Mapped[str]
    created: Mapped[datetime] = mapped_column(default=now)


class Item(Base):
    __tablename__ = "items"
    id: Mapped[str] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(index=True)
    score: Mapped[int]
    phash: Mapped[str]
    fingerprint: Mapped[str]
    info: Mapped[dict[str, Any]] = mapped_column(JSON)
    embedding: Mapped[list[float]] = mapped_column(JSON().with_variant(Vector(768), "postgresql"))


class Member(Base):
    __tablename__ = "members"
    id: Mapped[str] = mapped_column(primary_key=True, default=uid)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str]
    role: Mapped[str]


class Login(Base):
    __tablename__ = "logins"
    digest: Mapped[str] = mapped_column(primary_key=True)
    member: Mapped[str] = mapped_column(ForeignKey("members.id", ondelete="CASCADE"), index=True)
    expires: Mapped[datetime]


class Cohort(Base):
    __tablename__ = "cohorts"
    code: Mapped[str] = mapped_column(primary_key=True)
    owner: Mapped[str] = mapped_column(ForeignKey("members.id", ondelete="CASCADE"), index=True)
    name: Mapped[str]
    kind: Mapped[str]


class Enrollment(Base):
    __tablename__ = "enrollments"
    member: Mapped[str] = mapped_column(
        ForeignKey("members.id", ondelete="CASCADE"), primary_key=True
    )
    code: Mapped[str] = mapped_column(
        ForeignKey("cohorts.code", ondelete="CASCADE"), primary_key=True
    )
    joined: Mapped[datetime] = mapped_column(default=now)
    alias: Mapped[str]
