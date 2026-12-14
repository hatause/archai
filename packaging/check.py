import os
import socket
import subprocess
import time
import uuid
from pathlib import Path

import httpx

root = Path(__file__).resolve().parents[1]
base = root / "tmp" / ("Проверка ArchMentor " + uuid.uuid4().hex[:8])
env = {
    k: v
    for k, v in os.environ.items()
    if k.upper()
    in (
        "SYSTEMROOT",
        "USERPROFILE",
        "TEMP",
        "TMP",
        "WINDIR",
        "LOCALAPPDATA",
        "APPDATA",
        "PROGRAMDATA",
        "COMSPEC",
    )
}
env.update(PATH=os.environ["SystemRoot"] + r"\System32", ARCHMENTOR_NO_BROWSER="1")
print(base, flush=True)
subprocess.run(
    f'"{root / "ArchMentor-AI-Setup.exe"}" /S /D={base}',
    env=env,
    check=True,
    timeout=240,
)
assert not (base / ".env").exists() and not (base / "apps/api/arch.db").exists()
assert len(list((base / "dataset/items").rglob("*.jpg"))) == 15
cmd = [base / "python/python.exe", "-B", base / "start.py"]
session = uuid.uuid4().hex
with httpx.Client(trust_env=False, timeout=30) as client:
    for i in range(2):
        app = subprocess.Popen(cmd, cwd=base, env=env, stdin=subprocess.DEVNULL)
        try:
            for _ in range(120):
                time.sleep(1)
                assert app.poll() is None
                if not (base / "running.port").exists():
                    continue
                port = int((base / "running.port").read_text())
                url = f"http://127.0.0.1:{port}"
                try:
                    if not client.get(
                        "http://127.0.0.1:18080/api/v1/health"
                    ).is_success:
                        continue
                    r = client.get(url + "/api/v1/health")
                    if r.is_success and r.json() == {"ok": True, "demo": True}:
                        break
                except httpx.HTTPError:
                    pass
            else:
                raise TimeoutError
            for route in ["/", "/try", "/admin", "/api/v1/dataset/showcase"]:
                print(
                    route,
                    client.get(url + route).raise_for_status().status_code,
                    flush=True,
                )
            if not i:
                subprocess.run(cmd, cwd=base, env=env, check=True, timeout=20)
                pic = base / "dataset/items/academic_drawing/100/study.jpg"
                result = (
                    client.post(
                        url + "/api/v1/analyze",
                        files={"image": ("study.jpg", pic.read_bytes(), "image/jpeg")},
                        data={"kind": "academic_drawing", "session_id": session},
                    )
                    .raise_for_status()
                    .json()
                )
                print(
                    "Analyze",
                    result["demo"],
                    result["overall_score"],
                    len(result["issues"]),
                    flush=True,
                )
                assert result["demo"]
                settings = (base / ".env").read_bytes()
            else:
                assert settings == (base / ".env").read_bytes()
                import sqlite3

                with sqlite3.connect(base / "apps/api/arch.db") as db:
                    assert db.execute(
                        "select count(*) from analyses where id=?", (result["id"],)
                    ).fetchone() == (1,)
                    assert db.execute("select count(*) from items").fetchone() == (15,)
                subprocess.run(
                    [
                        "node",
                        "apps/web/node_modules/@playwright/test/cli.js",
                        "test",
                        "--config=packaging/playwright.config.cjs",
                    ],
                    cwd=root,
                    env=dict(os.environ, ARCHMENTOR_TEST_URL=url),
                    check=True,
                    timeout=180,
                )
        finally:
            app.terminate()
            app.wait(timeout=10)
            time.sleep(2)
        for n in (port, 18080):
            with socket.socket() as s:
                s.settimeout(0.3)
                assert s.connect_ex(("127.0.0.1", n)) != 0
print("PASS")
