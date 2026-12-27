"""Unlock a private installer once, then use Windows user-bound DPAPI storage."""

import ctypes as c
import getpass
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "gemini.bin"
SAVED = ROOT / "activation.dpapi"
TAG = b"ArchMentor/Gemini/v1"


class Blob(c.Structure):
    _fields_ = [("size", c.c_uint32), ("data", c.c_void_p)]


def dpapi(raw, protect):
    buf = c.create_string_buffer(raw)
    src, dst = Blob(len(raw), c.addressof(buf)), Blob()
    crypt = c.WinDLL("crypt32", use_last_error=True)
    call = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    if not call(c.byref(src), None, None, None, None, 1, c.byref(dst)):
        raise c.WinError(c.get_last_error())
    try:
        return c.string_at(dst.data, dst.size)
    finally:
        c.windll.kernel32.LocalFree(c.c_void_p(dst.data))


def unlock():
    packet = PACKAGE.read_bytes()

    def read(key):
        return json.loads(AESGCM(key).decrypt(packet[:12], packet[12:], TAG))

    if SAVED.exists():
        try:
            return read(dpapi(SAVED.read_bytes(), False))
        except (InvalidTag, OSError, ValueError):
            print("Требуется повторная активация.")
    print(
        "ArchMentor AI • Gemini\nПри анализе фото передаётся в Google Gemini. Нужен интернет."
    )
    print("Введите код из файла активации. При вводе символы скрыты.", flush=True)
    for _ in range(3):
        try:
            code = getpass.getpass("Код активации: ") if sys.stdin.isatty() else input()
        except EOFError:
            break
        normalized = "".join(code.upper().split()).replace("-", "")
        key = hashlib.sha256(normalized.encode()).digest()
        try:
            config = read(key)
        except InvalidTag:
            print("Код не подходит к этой сборке.", flush=True)
            continue
        temp = SAVED.with_suffix(".new")
        temp.write_bytes(dpapi(key, True))
        temp.replace(SAVED)
        return config
    raise RuntimeError("Нет активации. Запустите ArchMentor AI снова и введите код.")


def seed():
    """Upgrade only untouched study placeholders, preserving the user's own catalog."""
    directory = ROOT / "dataset"
    studies = json.loads((ROOT / "studies.json").read_bytes())
    with sqlite3.connect(ROOT / "apps/api/arch.db") as db:
        for row in studies:
            pic = directory / row["info"]["path"]
            if (
                not pic.is_file()
                or hashlib.sha256(pic.read_bytes()).hexdigest() != row["hash"]
            ):
                continue
            db.execute(
                """INSERT INTO items(id, kind, score, phash, info, fingerprint, embedding)
                VALUES (:id, :kind, :score, :phash, :info, :fingerprint, :embedding)
                ON CONFLICT(id) DO UPDATE SET info=excluded.info, fingerprint=excluded.fingerprint,
                embedding=excluded.embedding, phash=excluded.phash
                WHERE json_extract(items.info,'$.placeholder')=1 AND
                json_extract(items.info,'$.path')=json_extract(excluded.info,'$.path')""",
                dict(
                    row,
                    info=json.dumps(row["info"]),
                    embedding=json.dumps(row["embedding"]),
                ),
            )


if __name__ == "__main__":
    seed()
