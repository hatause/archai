import asyncio
from datetime import timedelta
from hashlib import sha256
from secrets import token_hex, token_urlsafe
from statistics import mean
from typing import Annotated, Literal, cast

from argon2 import PasswordHasher, exceptions
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field, SecretStr
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from core import Analysis, Cohort, Enrollment, Login, Member, cfg, now, sessions
from limits import address, limit
from schemas import Kind

COOKIE = "arch_login"
DAYS = 14
hasher = PasswordHasher()
dummy = hasher.hash(token_urlsafe(24))
slots = asyncio.Semaphore(3)
Role = Literal["student", "teacher"]


class Credentials(BaseModel):
    email: EmailStr
    password: SecretStr


class SignUp(Credentials):
    role: Role


class GroupForm(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    kind: Kind


class Join(BaseModel):
    code: str = Field(min_length=8, max_length=20)
    consent: Literal[True]


class Record(BaseModel):
    alias: str
    count: int
    before: int | None
    after: int | None


class Group(GroupForm):
    code: str
    records: list[Record]
    paired: int
    mean_delta: float | None


class Profile(BaseModel):
    email: str
    role: Role
    groups: list[Group]


def guard(request: Request) -> None:
    if request.method != "GET" and request.headers.get("X-Arch-Client") != "web":
        raise HTTPException(403, "client_header")
    if request.method != "GET":
        limit("auth:" + address(request), 15)


router = APIRouter(prefix="/api/v1/account", dependencies=[Depends(guard)])


def digest(key: str) -> str:
    return sha256(key.encode()).hexdigest()


def space(member: Member) -> str:
    return "acct:" + member.id


async def current(request: Request) -> Member | None:
    key = request.cookies.get(COOKIE)
    if not key:
        return None
    async with sessions() as db:
        return await db.scalar(
            select(Member)
            .join(Login, Login.member == Member.id)
            .where(Login.digest == digest(key), Login.expires > now())
        )


async def owner(request: Request, sid: str) -> str:
    user = await current(request)
    if user:
        return space(user)
    if sid.startswith("acct:"):
        raise HTTPException(403, "private")
    return sid


async def required(request: Request) -> Member:
    member = await current(request)
    if member is None:
        raise HTTPException(401, "sign_in")
    return member


User = Annotated[Member, Depends(required)]


async def issue(
    db: AsyncSession, user: Member, request: Request, response: Response
) -> dict[str, bool]:
    key = token_urlsafe(32)
    old = digest(request.cookies.get(COOKIE, ""))
    await db.execute(delete(Login).where((Login.expires <= now()) | (Login.digest == old)))
    db.add(Login(member=user.id, digest=digest(key), expires=now() + timedelta(days=DAYS)))
    await db.commit()
    response.set_cookie(
        COOKIE,
        key,
        max_age=DAYS * 86400,
        httponly=True,
        secure=cfg.secure_cookies,
        samesite="strict",
        path="/api/v1",
    )
    return {"ok": True}


@router.post("/register")
async def register(form: SignUp, request: Request, response: Response) -> dict[str, bool]:
    password = form.password.get_secret_value()
    if not 12 <= len(password) <= 128:
        raise HTTPException(422, "password_length")
    async with slots:
        hashed = await asyncio.to_thread(hasher.hash, password)
    async with sessions() as db:
        user = Member(email=form.email.lower(), role=form.role, password_hash=hashed)
        db.add(user)
        try:
            await db.flush()
        except IntegrityError:
            raise HTTPException(409, "email_taken") from None
        return await issue(db, user, request, response)


@router.post("/login")
async def login(form: Credentials, request: Request, response: Response) -> dict[str, bool]:
    password = form.password.get_secret_value()
    async with sessions() as db:
        user = await db.scalar(select(Member).where(Member.email == form.email.lower()))
        try:
            async with slots:
                await asyncio.to_thread(
                    hasher.verify, user.password_hash if user else dummy, password[:129]
                )
        except exceptions.VerificationError:
            raise HTTPException(401, "credentials") from None
        if not user:
            raise HTTPException(401, "credentials")
        return await issue(db, user, request, response)


@router.post("/logout")
async def logout(request: Request, response: Response) -> dict[str, bool]:
    async with sessions() as db:
        await db.execute(
            delete(Login).where(Login.digest == digest(request.cookies.get(COOKIE, "")))
        )
        await db.commit()
    response.delete_cookie(
        COOKIE, path="/api/v1", secure=cfg.secure_cookies, httponly=True, samesite="strict"
    )
    return {"ok": True}


@router.post("/groups")
async def create(form: GroupForm, user: User) -> dict[str, bool]:
    if user.role != "teacher":
        raise HTTPException(403, "teacher")
    if len(form.name.strip()) < 2:
        raise HTTPException(422, "name")
    async with sessions() as db:
        db.add(
            Cohort(owner=user.id, name=form.name.strip(), kind=form.kind, code=token_hex(5).upper())
        )
        await db.commit()
    return {"ok": True}


@router.post("/join")
async def join(form: Join, user: User) -> dict[str, bool]:
    if user.role != "student":
        raise HTTPException(403, "student")
    async with sessions() as db:
        group = await db.get(Cohort, form.code.upper().strip())
        if not group:
            raise HTTPException(404, "code")
        db.add(Enrollment(code=group.code, member=user.id, alias=token_hex(4).upper()))
        try:
            await db.commit()
        except IntegrityError:
            raise HTTPException(409, "joined") from None
    return {"ok": True}


@router.post("/groups/{code}/leave")
async def leave(code: str, user: User) -> dict[str, bool]:
    async with sessions() as db:
        await db.execute(
            delete(Enrollment).where(Enrollment.member == user.id, Enrollment.code == code)
        )
        await db.commit()
    return {"ok": True}


async def summary(db: AsyncSession, group: Cohort, user: Member) -> Group:
    enrollment = select(Enrollment).where(Enrollment.code == group.code)
    if user.role == "student":
        enrollment = enrollment.where(Enrollment.member == user.id)
    members = list(await db.scalars(enrollment))
    scores: dict[str, list[int]] = {m.member: [] for m in members}
    seen: set[tuple[str, str]] = set()
    # Never select images, email or critique text for the instructor.
    stmt = (
        select(Enrollment.member, Analysis.key, Analysis.result["overall_score"].as_integer())
        .join(Analysis, Analysis.session == ("acct:" + Enrollment.member))
        .where(
            Enrollment.code == group.code,
            Enrollment.member.in_(list(scores)),
            Analysis.created >= Enrollment.joined,
            Analysis.kind == group.kind,
            Analysis.result["demo"].as_boolean().is_(False),
            Analysis.result["overall_score"].as_integer() > 0,
            Analysis.result["sample"].as_boolean().is_(False),
            Analysis.result["recapture"].as_boolean().is_not(True),
        )
        .order_by(Analysis.created)
    )
    for mid, key, score in await db.execute(stmt):
        # Re-submission in a different language or university is not a new attempt.
        fingerprint = (mid, key.split(":")[2])
        if fingerprint not in seen:
            scores[mid].append(score)
        seen.add(fingerprint)
    records = []
    changes = []
    for member in members:
        series = scores[member.member]
        if len(series) > 1:
            changes.append(series[-1] - series[0])
        records.append(
            Record(
                alias=member.alias,
                count=len(series),
                before=series[0] if series else None,
                after=series[-1] if len(series) > 1 else None,
            )
        )
    return Group(
        code=group.code,
        name=group.name,
        kind=cast(Kind, group.kind),
        records=records,
        paired=len(changes),
        mean_delta=round(mean(changes), 1) if changes else None,
    )


@router.get("/me")
async def profile(request: Request, response: Response) -> Profile | None:
    response.headers["Cache-Control"] = "private, no-store"
    user = await current(request)
    if not user:
        return None
    async with sessions() as db:
        stmt = select(Cohort)
        if user.role == "teacher":
            stmt = stmt.where(Cohort.owner == user.id)
        else:
            stmt = stmt.join(Enrollment).where(Enrollment.member == user.id)
        groups = list(await db.scalars(stmt.order_by(Cohort.name)))
        return Profile(
            role=cast(Role, user.role),
            email=user.email,
            groups=[await summary(db, g, user) for g in groups],
        )
