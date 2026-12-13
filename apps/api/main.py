import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from datetime import timedelta
from pathlib import Path
from time import time
from typing import Annotated, Literal, cast

from fastapi import FastAPI, Form, Header, HTTPException, Request, UploadFile
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from accounts import owner
from accounts import router as account_routes
from ai import assess, revisit
from core import MEDIA as MEDIA
from core import Analysis, Item, Signup, cfg, log, now, sessions, uid
from limits import address, limit
from limits import rates as rates
from photos import LIMIT, prepare
from schemas import AnalysisResult, Comparison, Entry, History, Kind, Lang, Progress, Result
from sheets import correct, preview, register, registered_photo
from vision import VERSION

prefix = "/api/v1"


async def purge() -> None:
    while True:
        try:
            async with sessions() as db:
                saved = set(await db.scalars(select(Analysis.id).where(Analysis.saved)))
            for path in MEDIA.glob("*.jpg"):
                if (
                    path.stem.removesuffix(".sheet") not in saved
                    and time() - path.stat().st_mtime > cfg.upload_ttl_hours * 3600
                ):
                    path.unlink(missing_ok=True)
        except Exception as e:
            log.error("cleanup", reason=type(e).__name__)
        await asyncio.sleep(300)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    MEDIA.mkdir(exist_ok=True)
    task = asyncio.create_task(purge())
    yield
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task


app = FastAPI(title="ArchMentor AI", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[cfg.cors_origin],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation(request: Request, error: RequestValidationError) -> Response:
    # Do not echo credential-bearing input in request validation responses.
    if (
        request.url.path.startswith(prefix + "/account/")
        or request.url.path == prefix + "/admin/login"
    ):
        return JSONResponse(status_code=422, content={"detail": "invalid_form"})
    return await request_validation_exception_handler(request, error)


app.include_router(account_routes)
Session = Annotated[str, Header(min_length=16, max_length=100, alias="X-Session-ID")]

work_locks = [asyncio.Lock() for _ in range(128)]
locks = [asyncio.Lock() for _ in range(128)]


@app.get(prefix + "/health")
def health() -> dict[str, bool]:
    return {"ok": True, "demo": cfg.demo}


@app.post(prefix + "/waitlist")
async def waitlist(entry: Entry, request: Request) -> dict[str, bool]:
    limit("mail" + address(request), 12)
    async with sessions() as db:
        db.add(Signup(email=entry.email.lower(), role=entry.role))
        try:
            await db.commit()
        except IntegrityError:
            await db.rollback()
    return {"ok": True}


def picture(a: Analysis) -> Path:
    return MEDIA / (a.id + ".jpg")


def working(a: Analysis) -> Path:
    if a.result.get("alignment") in ("perspective", "rotation"):
        return MEDIA / (a.id + ".sheet.jpg")
    return picture(a)


def available(a: Analysis) -> bool:
    return (
        picture(a).is_file()
        and working(a).is_file()
        and (a.saved or now() - a.created < timedelta(hours=cfg.upload_ttl_hours))
    )


def result(a: Analysis) -> Result:
    return Result(
        **a.result,
        id=a.id,
        kind=cast(Kind, a.kind),
        saved=a.saved,
        image_url=f"{prefix}/analyses/{a.id}/photo" if available(a) else None,
    )


@app.post(prefix + "/analyze")
async def analyze(
    request: Request,
    image: UploadFile,
    kind: Annotated[Kind, Form()],
    session_id: Annotated[str, Form(min_length=16, max_length=100)],
    university: Annotated[str, Form(max_length=100)] = "",
    lang: Annotated[Lang, Form()] = "ru",
    auto_align: Annotated[bool, Form()] = True,
    previous_id: Annotated[str, Form(max_length=64)] = "",
) -> Result:
    limit("ip" + address(request), 30)
    previous = await owned(previous_id, session_id, request) if previous_id else None
    if previous:
        if previous.kind != kind:
            raise HTTPException(422, "different_subject")
        if not available(previous):
            raise HTTPException(410, "expired")
        university = previous.result.get("university", university)
    session_id = await owner(request, session_id)
    limit("sid" + session_id, 10)
    photo = await asyncio.to_thread(prepare, await image.read(LIMIT + 1), image.filename or "")
    source_digest = photo.digest
    if previous and source_digest == previous.result.get(
        "source_digest", previous.key.split(":")[3] if previous.key.count(":") >= 3 else ""
    ):
        raise HTTPException(409, "same_image")
    try:
        photo, alignment = await asyncio.to_thread(
            correct, photo, auto_align and kind != "model_photo"
        )
    except Exception as exc:
        log.warning("sheet_error", reason=type(exc).__name__)
        alignment = "unchanged"
    key = f"{VERSION}-sheet2:{kind}:{photo.phash}:{source_digest}:{lang}:{cfg.demo}:{alignment}:{university}"
    async with locks[hash(session_id) % 128], work_locks[hash(key) % 128], sessions() as db:
        # Keep links to earlier reviews strictly owner-scoped even on a global cache hit.
        query = select(Analysis).where(Analysis.key == key).order_by(Analysis.created.desc())
        own = await db.scalar(
            query.where(
                Analysis.session == session_id, Analysis.result["parent"].as_string() == previous_id
            )
        )
        if own and available(own):
            return result(own)
        cached = await db.scalar(query)
        count = await db.scalar(
            select(func.count())
            .select_from(Analysis)
            .where(
                Analysis.session == session_id,
                Analysis.created > now() - timedelta(days=7),
                Analysis.result["fallback"].as_boolean().is_(False),
            )
        )
        if (count or 0) >= (cfg.demo_limit if cfg.demo else cfg.weekly_limit):
            raise HTTPException(429, "Исчерпан лимит проверок за неделю")
        old = b""
        if previous:
            try:
                old = await asyncio.to_thread(working(previous).read_bytes)
            except FileNotFoundError:
                raise HTTPException(410, "expired") from None
        fields = set(AnalysisResult.model_fields) | {"demo", "fallback", "anchors", "bindings"}
        payload = (
            {k: v for k, v in cached.result.items() if k in fields}
            if cached
            else await assess(db, photo, kind, lang, university)
        )
        payload.update(
            parent=previous_id,
            alignment=alignment,
            source_digest=source_digest,
            university=university,
        )
        payload["sample"] = bool(
            await db.scalar(select(Item.id).where(Item.phash == photo.phash).limit(1))
        ) or (image.filename or "").startswith("study-")
        if previous:
            try:
                matrix, same = await asyncio.to_thread(register, old, photo.small)
            except Exception as exc:
                log.warning("registration_error", reason=type(exc).__name__)
                matrix, same = None, False
            comparison = Comparison(
                previous_id=previous.id,
                match="recapture" if same else "registered" if matrix else "unverified",
            )
            if (
                matrix
                and not same
                and not payload["demo"]
                and payload["overall_score"] > 0
                and previous.result["overall_score"] > 0
            ):
                comparison.findings = await revisit(
                    result(previous),
                    old
                    if working(previous) != picture(previous)
                    else await asyncio.to_thread(preview, old),
                    photo.small,
                    lang,
                )
            payload.update(comparison=comparison.model_dump(), matrix=matrix, recapture=same)
        a = Analysis(
            id=uid(),
            session=session_id,
            kind=kind,
            key=uid() if payload["fallback"] else key,
            result=payload,
        )
        db.add(a)
        try:
            await asyncio.to_thread(picture(a).write_bytes, photo.original)
            if working(a) != picture(a):
                await asyncio.to_thread(working(a).write_bytes, photo.small)
            await db.commit()
        except Exception:
            picture(a).unlink(missing_ok=True)
            working(a).unlink(missing_ok=True)
            raise
        log.info("analysis", kind=kind, demo=payload["demo"], cached=bool(cached))
        return result(a)


async def owned(id: str, sid: str, request: Request) -> Analysis:
    sid = await owner(request, sid)
    async with sessions() as db:
        a = await db.get(Analysis, id)
        if not a or a.session != sid:
            raise HTTPException(404, "Нет такого разбора")
        return a


@app.get(prefix + "/analyses/{id}")
async def analysis(id: str, sid: Session, request: Request) -> Result:
    return result(await owned(id, sid, request))


@app.get(prefix + "/analyses/{id}/photo")
async def photo(
    id: str,
    sid: Session,
    request: Request,
    view: Literal["working", "original", "registered"] = "working",
) -> Response:
    a = await owned(id, sid, request)
    if not available(a):
        raise HTTPException(410, "Срок хранения истёк")
    headers = {"Cache-Control": "private, no-store"}
    if view == "registered":
        if not a.result.get("matrix"):
            raise HTTPException(404, "no_match")
        prev = await owned(a.result["parent"], sid, request)
        if not available(prev):
            raise HTTPException(410, "expired")
        data = await asyncio.to_thread(
            registered_photo,
            working(prev).read_bytes(),
            working(a).read_bytes(),
            a.result["matrix"],
        )
        return Response(data, media_type="image/jpeg", headers=headers)
    return FileResponse(picture(a) if view == "original" else working(a), headers=headers)


@app.post(prefix + "/analyses/{id}/save")
async def save(id: str, sid: Session, request: Request) -> Result:
    a = await owned(id, sid, request)
    if not available(a):
        raise HTTPException(410, "Срок хранения истёк")
    a.saved = True
    async with sessions() as db:
        db.add(a)
        await db.commit()
    return result(a)


@app.get(prefix + "/me/progress")
async def progress(sid: Session, request: Request) -> Progress:
    sid = await owner(request, sid)
    async with sessions() as db:
        rows = (
            await db.scalars(
                select(Analysis).where(Analysis.session == sid).order_by(Analysis.created)
            )
        ).all()
        history = []
        exercises = []
        for a in rows:
            r = result(a)
            skills: dict[str, int] = {
                m.criterion: round(100 * m.points / m.maximum) for m in r.score_breakdown
            }
            retake = bool(a.result.get("recapture"))
            if not retake:
                exercises = r.exercises
            if retake or (r.quality_warning and r.overall_score == 0):
                skills = {}
            elif a.kind == "axonometry":
                skills["axonometry"] = r.overall_score
            history.append(
                History(
                    id=a.id,
                    kind=r.kind,
                    previous_id=a.result.get("parent") or None,
                    recapture=retake,
                    date=a.created.isoformat() + "Z",
                    score=r.overall_score,
                    skills=skills,
                    demo=r.demo,
                )
            )
        return Progress(history=history, exercises=exercises)


from dataset import admin, public  # noqa: E402

app.include_router(admin)
app.include_router(public)
