"""Private installer smoke test. Uses a single generated study image, never a user upload."""

import hashlib
import os
import sqlite3
import subprocess
import tempfile
import time
import uuid
from contextlib import closing
from pathlib import Path

import httpx
from dotenv import dotenv_values

root = Path(__file__).resolve().parents[1]
setup = root / "ArchMentor-AI-Gemini-Setup.exe"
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
with tempfile.TemporaryDirectory(dir=root / "tmp", prefix="Тест Gemini ") as folder:
    base = Path(folder)
    subprocess.run(f'"{setup}" /S /D={base}', env=env, check=True, timeout=210)
    ident = hashlib.sha256((base / "gemini.bin").read_bytes()).hexdigest()[:10]
    card = Path(env["LOCALAPPDATA"]) / "ArchMentor-Activation" / f"Gemini-{ident}.txt"
    code = card.read_bytes().strip()
    secret = dotenv_values(root / ".env", interpolate=False)["GEMINI_API_KEY"].encode()
    assert not (base / ".env").exists()
    cmd = [base / "python/python.exe", "-B", "-X", "utf8", base / "start.py"]
    print("Installed", flush=True)

    def check_output(data):
        assert secret not in data and code not in data

    bad = subprocess.run(
        cmd,
        cwd=base,
        env=env,
        input=b"bad\n" * 3,
        check=False,
        capture_output=True,
        timeout=20,
    )
    assert bad.returncode and not (base / "activation.dpapi").exists()
    assert "Нет активации" in bad.stderr.decode("utf8")
    print("Rejected wrong code", flush=True)
    with httpx.Client(trust_env=False, timeout=128) as client:
        for i in range(2):
            app = subprocess.Popen(
                cmd,
                cwd=base,
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            try:
                if not i:
                    app.stdin.write(code + b"\n")
                app.stdin.close()
                for _ in range(90):
                    time.sleep(1)
                    if app.poll() is not None:
                        data = app.stdout.read()
                        check_output(data)
                        print(data.decode("utf8"))
                        raise RuntimeError("Startup failed")
                    if not (base / "running.port").exists():
                        continue
                    port = int((base / "running.port").read_text())
                    url = f"http://127.0.0.1:{port}"
                    try:
                        r = client.get(url + "/api/v1/health", timeout=2)
                        if r.is_success:
                            assert r.json() == {"ok": True, "demo": False}
                            break
                    except httpx.HTTPError:
                        pass
                else:
                    raise TimeoutError
                assert (base / "activation.dpapi").is_file()
                assert client.get(url + "/try").status_code == 200
                with closing(sqlite3.connect(base / "apps/api/arch.db")) as db:
                    assert db.execute("SELECT count(*) FROM items").fetchone() == (15,)
                print("Ready", i + 1, r.json(), flush=True)
                if not i and os.environ.get("TEST_LIVE_GEMINI") == "1":
                    pic = base / "dataset/items/academic_drawing/80/study.jpg"
                    result = (
                        client.post(
                            url + "/api/v1/analyze",
                            files={
                                "image": ("study.jpg", pic.read_bytes(), "image/jpeg")
                            },
                            data={
                                "session_id": uuid.uuid4().hex,
                                "kind": "academic_drawing",
                            },
                        )
                        .raise_for_status()
                        .json()
                    )
                    print(
                        "Analysis",
                        {
                            k: result.get(k)
                            for k in [
                                "demo",
                                "fallback",
                                "overall_score",
                                "references_used",
                            ]
                        },
                        flush=True,
                    )
                    if result["demo"]:
                        for line in (base / "startup.log").read_bytes().splitlines():
                            if b"analysis_fallback" in line:
                                check_output(line)
                                print(line)
                    live = not result["demo"] and not result["fallback"]
            finally:
                if app.poll() is None:
                    app.terminate()
                app.wait(timeout=10)
                time.sleep(2)
            for file in [".env", "startup.log", "activation.dpapi"]:
                check_output((base / file).read_bytes())
    for p in base.rglob("*"):
        if p.is_file():
            check_output(p.read_bytes())
    print("No plaintext key or activation code in installation", flush=True)
    if os.environ.get("TEST_LIVE_GEMINI") == "1":
        assert live, "Gemini fallback"
print("PASS")
