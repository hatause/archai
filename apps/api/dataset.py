import asyncio
import hashlib
import json
import secrets
import sys
from collections import Counter
from datetime import date
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Form, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from filelock import FileLock
from google.genai import types as t
from PIL import Image
from pydantic import AnyHttpUrl, BaseModel, Field, TypeAdapter
from sqlalchemy import delete, select

from ai import embed, google, retry
from core import DATA as DATA
from core import ROOT as ROOT
from core import Item, cfg, engine, log, sessions, uid
from photos import LIMIT, prepare
from schemas import Kind, Unit

OPEN = {"CC0", "CC BY", "CC BY-SA", "Public Domain"}
QUEUE = DATA / "candidates/candidates.json"


class Metadata(BaseModel):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]+$")
    path: str
    kind: Kind
    score: Literal[100, 80, 50]
    university: str = ""
    author: str = ""
    source_url: str = ""
    license: str = ""
    consent: bool = False
    teacher_notes: str = Field(min_length=3)
    added_at: date
    phash: str = ""
    placeholder: bool = False

    def allowed(self) -> bool:
        return self.consent or self.license in OPEN


class Candidate(BaseModel):
    id: str = Field(default_factory=uid)
    title: str
    author: str = ""
    source_url: str
    thumbnail: str = ""
    kind: Kind
    license: str = ""
    confidence: Unit
    status: Literal["pending", "permission", "approved", "rejected"] = "pending"
    local: str = ""


def dump(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    tmp.replace(path)


def queue() -> list[Candidate]:
    return TypeAdapter(list[Candidate]).validate_json(QUEUE.read_bytes()) if QUEUE.exists() else []


def store(rows: list[Candidate]) -> None:
    dump(QUEUE, [x.model_dump() for x in rows])


async def index() -> dict[str, Any]:
    counts: Counter[str] = Counter()
    skipped = []
    updated = 0
    files = {
        p.relative_to(DATA).as_posix(): p
        for p in (DATA / "items").rglob("*")
        if p.suffix.lower() in {".jpg", ".jpeg", ".webp", ".png", ".heic"}
    }
    entries = json.loads((DATA / "metadata.json").read_text(encoding="utf8"))
    for path in files.values():
        if path.with_suffix(".json").exists():
            try:
                entries.append(json.loads(path.with_suffix(".json").read_text(encoding="utf8")))
            except ValueError:
                skipped.append(f"{path.name}: invalid JSON")
    model = "mock" if cfg.demo else cfg.embed_model
    seen: set[tuple[str, str]] = set()
    ids: set[str] = set()
    async with sessions() as db:
        old = {x.id: x for x in await db.scalars(select(Item))}
        vectors = {
            r.info["digest"]: r.embedding for r in old.values() if r.info.get("model") == model
        }
        for row in entries:
            try:
                if not isinstance(row, dict):
                    skipped.append("malformed metadata")
                    continue
                m = Metadata.model_validate(row)
                if not m.allowed():
                    raise ValueError("license or consent required")
                if m.id in ids:
                    raise ValueError("duplicate id")
                if not m.path.startswith(f"items/{m.kind}/{m.score}/") or m.path not in files:
                    raise ValueError("file or category mismatch")
                p = files.pop(m.path)
                if not p.resolve().is_relative_to((DATA / "items").resolve()):
                    raise ValueError("path")
                raw = p.read_bytes()
                fingerprint = hashlib.sha256(
                    raw + m.model_dump_json().encode() + model.encode()
                ).hexdigest()
                last = old.get(m.id)
                if last and last.fingerprint == fingerprint:
                    phash = last.phash
                    if (m.kind, phash) in seen:
                        raise ValueError("duplicate pHash")
                else:
                    photo = await asyncio.to_thread(prepare, raw, p.name)
                    phash = photo.phash
                    if (m.kind, phash) in seen:
                        raise ValueError("duplicate pHash")
                    if photo.digest not in vectors:
                        vectors[photo.digest] = await embed(photo)
                    info = dict(
                        m.model_dump(mode="json"), phash=phash, model=model, digest=photo.digest
                    )
                    await db.merge(
                        Item(
                            id=m.id,
                            kind=m.kind,
                            score=m.score,
                            phash=phash,
                            info=info,
                            fingerprint=fingerprint,
                            embedding=vectors[photo.digest],
                        )
                    )
                    updated += 1
                seen.add((m.kind, phash))
                ids.add(m.id)
                counts[f"{m.kind}/{m.score}"] += 1
            except Exception as exc:
                reason = (
                    str(exc)[:150]
                    if isinstance(exc, (ValueError, HTTPException))
                    else type(exc).__name__
                )
                skipped.append(f"{row.get('id')}: {reason}")
        await db.execute(delete(Item).where(Item.id.notin_(ids)))
        await db.commit()
    return dict(
        total=len(ids),
        updated=updated,
        by_level=dict(counts),
        skipped=skipped + [f"{p}: no metadata" for p in files],
    )


def local_candidates() -> list[Candidate]:
    return [
        Candidate(
            title=p.name,
            local=p.name,
            source_url="local:" + p.name,
            kind="technical_drawing"
            if p.stem in ["4", "sttt"]
            else "academic_drawing"
            if p.stem in ["1", "3"]
            else "composition",
            confidence=0.7,
        )
        for p in [*(ROOT / f"{i}.jpg" for i in range(1, 9)), ROOT / "sttt.pdf"]
        if p.exists()
    ]


async def discover() -> None:
    found = local_candidates()
    if not cfg.demo:
        for query in [
            "студенческие работы академический рисунок архитектурная графика аксонометрия Алматы",
            "сәулет студенттерінің дипломдық макеттері және композиция эскиздері",
            "student architecture models technical drawings design studio open license",
        ]:
            try:
                prompt = (
                    query
                    + ". Google Search. Find 3 student works. Only JSON array of objects: title, author, source_url (actual source page), thumbnail (https or empty), license (exact evidence or empty), confidence (0..1), kind (academic_drawing, technical_drawing, axonometry, composition, model_photo). Never invent licenses."
                )

                async def search(q: str = prompt) -> t.GenerateContentResponse:
                    return await google().aio.models.generate_content(
                        model=cfg.gemini_model,
                        contents=q,
                        config=t.GenerateContentConfig(
                            tools=[t.Tool(google_search=t.GoogleSearch())]
                        ),
                    )

                res = await retry(search)
                if not res.candidates or not res.candidates[0].grounding_metadata:
                    raise ValueError("ungrounded")
                raw = res.text or ""
                for data in json.loads(raw[raw.index("[") : raw.rindex("]") + 1]):
                    c = Candidate.model_validate(
                        {
                            k: v
                            for k, v in data.items()
                            if k not in ["status", "id", "local"] and v is not None
                        }
                    )
                    for url in [c.source_url, c.thumbnail]:
                        if url:
                            TypeAdapter(AnyHttpUrl).validate_python(url)
                    found.append(c)
            except Exception as e:
                log.warning("search_failed", reason=type(e).__name__, code=getattr(e, "code", None))
    QUEUE.parent.mkdir(exist_ok=True, parents=True)
    with FileLock(str(QUEUE) + ".lock"):
        rows = queue()
        before = len(rows)
        for c in found:
            if not any(x.source_url == c.source_url for x in rows):
                rows.append(c)
        store(rows)
        log.info("candidates", added=len(rows) - before, total=len(rows), demo=cfg.demo)


def auth(authorization: Annotated[str, Header()] = "") -> None:
    if not cfg.admin_token or not secrets.compare_digest(
        authorization.encode(), ("Bearer " + cfg.admin_token).encode()
    ):
        raise HTTPException(401, "Неверный токен")


admin = APIRouter(prefix="/api/v1/admin", dependencies=[Depends(auth)])
public = APIRouter(prefix="/api/v1/dataset")


@admin.post("/login")
def login() -> dict[str, bool]:
    return {"ok": True}


@admin.get("/candidates")
def candidates() -> list[Candidate]:
    return queue()


@admin.get("/candidates/{id}/preview")
def preview(id: str) -> FileResponse:
    c = next((x for x in queue() if x.id == id), None)
    if not c or not c.local or c.local not in {x.local for x in local_candidates()}:
        raise HTTPException(404)
    return FileResponse(ROOT / c.local, headers={"Cache-Control": "no-store"})


@admin.get("/dataset/items")
async def items() -> list[Metadata]:
    async with sessions() as db:
        return [
            Metadata.model_validate(i.info)
            for i in await db.scalars(select(Item).order_by(Item.score.desc()))
        ]


@public.get("/showcase")
async def showcase() -> list[Metadata]:
    return [m for m in await items() if m.allowed()]


@lru_cache(maxsize=48)
def display_image(path: Path, stamp: int, thumb: bool) -> bytes:
    photo = prepare(path.read_bytes(), path.name)
    if not thumb:
        return photo.small
    im = Image.open(BytesIO(photo.small))
    im.thumbnail((640, 640))
    buf = BytesIO()
    im.save(buf, "WEBP", quality=82)
    return buf.getvalue()


@public.get("/image/{id}")
async def image(id: str, thumb: bool = False) -> Response:
    async with sessions() as db:
        item = await db.get(Item, id)
        if not item or not Metadata.model_validate(item.info).allowed():
            raise HTTPException(404)
        path = DATA / item.info["path"]
        if not path.is_file():
            raise HTTPException(404)
        content = await asyncio.to_thread(display_image, path, path.stat().st_mtime_ns, thumb)
        return Response(
            content,
            media_type="image/webp" if thumb else "image/jpeg",
            headers={"Cache-Control": "public,max-age=600"},
        )


@admin.post("/dataset/reindex")
async def reindex() -> dict[str, Any]:
    return await index()


def change(id: str, status: Literal["approved", "permission", "rejected"]) -> Candidate:
    with FileLock(str(QUEUE) + ".lock"):
        rows = queue()
        for c in rows:
            if c.id == id and c.status in {"pending", "permission"}:
                c.status = status
                store(rows)
                return c
    raise HTTPException(404)


@admin.post("/candidates/{id}/reject")
def reject(id: str) -> Candidate:
    return change(id, "rejected")


@admin.post("/candidates/{id}/permission")
def permission(id: str) -> Candidate:
    return change(id, "permission")


@admin.post("/candidates/{id}/approve")
async def approve(
    id: str,
    kind: Annotated[Kind, Form()],
    score: Annotated[int, Form()],
    teacher_notes: Annotated[str, Form(min_length=3)],
    license: Annotated[str, Form()] = "",
    consent: Annotated[bool, Form()] = False,
    image: UploadFile | None = None,
) -> Candidate:
    c = next((x for x in queue() if x.id == id and x.status in {"pending", "permission"}), None)
    if not c:
        raise HTTPException(404)
    if not consent and license not in OPEN:
        raise HTTPException(422, "Нужна открытая лицензия или согласие")
    if score not in [100, 80, 50] or len(teacher_notes.strip()) < 3:
        raise HTTPException(422, "Проверьте оценку и заметку")
    if image:
        photo = prepare(await image.read(LIMIT + 1), image.filename or "")
    elif c.local.endswith(".jpg") and c.local in {x.local for x in local_candidates()}:
        photo = prepare((ROOT / c.local).read_bytes(), c.local)
    else:
        raise HTTPException(422, "Прикрепите разрешённое изображение")
    path = DATA / "items" / kind / str(score) / (id + ".local.jpg")
    clean = prepare(photo.original, path.name)
    m = Metadata.model_validate(
        dict(
            id=id,
            path=path.relative_to(DATA).as_posix(),
            kind=kind,
            score=score,
            author=c.author,
            source_url=c.source_url,
            license=license,
            consent=consent,
            teacher_notes=teacher_notes,
            added_at=date.today(),
            phash=clean.phash,
        )
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(photo.original)
    dump(path.with_suffix(".json"), m.model_dump(mode="json"))
    await index()
    async with sessions() as db:
        if not await db.get(Item, id):
            path.unlink(missing_ok=True)
            path.with_suffix(".json").unlink(missing_ok=True)
            raise HTTPException(409, "Дубликат или ошибка индексации")
    return change(id, "approved")


async def cli() -> None:
    if sys.argv[1] == "index":
        print(json.dumps(await index(), indent=2, ensure_ascii=False))
    elif sys.argv[1] == "discover":
        await discover()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(cli())
