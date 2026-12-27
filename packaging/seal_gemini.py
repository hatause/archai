"""Build only on the owner's PC. No .env, user records or activation code enter staging."""

import base64
import hashlib
import json
import math
import os
import secrets
import sqlite3
import sys
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from dotenv import dotenv_values
from photos import prepare

root = Path(__file__).resolve().parents[1]
stage = Path(sys.argv[1]).resolve()
cfg = dotenv_values(root / ".env", interpolate=False)
if not cfg.get("GEMINI_API_KEY") or not cfg.get("GEMINI_MODEL"):
    raise SystemExit("Configure the API key and model locally first.")
model = cfg.get("EMBED_MODEL") or "gemini-embedding-2"
config = {
    "GEMINI_API_KEY": cfg["GEMINI_API_KEY"],
    "GEMINI_MODEL": cfg["GEMINI_MODEL"],
    "EMBED_MODEL": model,
    "MOCK_AI": "false",
}
records = []
# Include only numeric vectors for exact matches of the bundled sample images.
with sqlite3.connect((root / "apps/api/arch.db").as_uri() + "?mode=ro", uri=True) as db:
    for m in json.loads((stage / "dataset/metadata.json").read_bytes()):
        if not m["placeholder"] or not m["path"].endswith("/study.jpg"):
            continue
        raw = (stage / "dataset" / m["path"]).read_bytes()
        photo = prepare(raw, "study.jpg")
        res = db.execute(
            """SELECT embedding FROM items WHERE id=? AND
            json_extract(info,'$.model')=? AND json_extract(info,'$.digest')=?""",
            (m["id"], model, photo.digest),
        ).fetchone()
        if not res:
            raise SystemExit("No cached Gemini embedding for " + m["id"])
        vec = json.loads(res[0])
        if len(vec) != 768 or not all(math.isfinite(v) for v in vec):
            raise ValueError("Bad vector")
        records.append(
            {
                "id": m["id"],
                "kind": m["kind"],
                "score": m["score"],
                "phash": photo.phash,
                "info": dict(m, phash=photo.phash, model=model, digest=photo.digest),
                "hash": hashlib.sha256(raw).hexdigest(),
                "embedding": vec,
                "fingerprint": hashlib.sha256(
                    raw
                    + json.dumps(m, ensure_ascii=False, separators=(",", ":")).encode()
                    + model.encode()
                ).hexdigest(),
            }
        )
if len(records) != 15:
    raise SystemExit("Expected 15 studies")
(stage / "studies.json").write_text(json.dumps(records), encoding="utf8")
code = base64.b32encode(secrets.token_bytes(20)).decode()
nonce = secrets.token_bytes(12)
cipher = AESGCM(hashlib.sha256(code.encode()).digest())
packet = nonce + cipher.encrypt(
    nonce, json.dumps(config).encode(), b"ArchMentor/Gemini/v1"
)
out = Path(os.environ["LOCALAPPDATA"]) / "ArchMentor-Activation"
out.mkdir(exist_ok=True)
card = out / ("Gemini-" + hashlib.sha256(packet).hexdigest()[:10] + ".txt")
with card.open("x", encoding="utf8") as f:
    f.write("-".join(code[i : i + 4] for i in range(0, len(code), 4)) + "\n")
(stage / "gemini.bin").write_bytes(packet)
print("Activation file:", card)
