"""Windows launcher for the local ArchMentor installation."""

import ctypes
import os
import secrets
import socket
import subprocess
import sys
import time
import traceback
import urllib.request
from ctypes import wintypes as w
from pathlib import Path

ROOT = Path(__file__).resolve().parent
API = ROOT / "apps/api"
PY = ROOT / "python/python.exe"
HOST = "127.0.0.1"
http = urllib.request.build_opener(urllib.request.ProxyHandler({}))
kernel = ctypes.WinDLL("kernel32", use_last_error=True)
kernel.CreateJobObjectW.restype = w.HANDLE
kernel.SetInformationJobObject.argtypes = [w.HANDLE, w.INT, w.LPVOID, w.DWORD]
kernel.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
kernel.CreateMutexW.restype = w.HANDLE


def job():
    # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE. Only the servers belong to this job.
    handle = kernel.CreateJobObjectW(None, None)
    limits = (w.DWORD * 36)()
    limits[4] = 0x2000
    if not (
        handle
        and kernel.SetInformationJobObject(handle, 9, limits, ctypes.sizeof(limits))
    ):
        raise ctypes.WinError(ctypes.get_last_error())

    return handle


def launch(handle, args, **options):
    child = subprocess.Popen(args, **options)
    if not kernel.AssignProcessToJobObject(handle, int(child._handle)):
        error = ctypes.WinError(ctypes.get_last_error())
        child.terminate()
        child.wait()
        raise error
    return child


def available(port):
    with socket.socket() as s:
        try:
            s.bind((HOST, port))
            return True
        except OSError:
            return False


def ready(url):
    try:
        with http.open(url, timeout=2) as res:
            return res.status == 200
    except OSError:
        return False


def browse(url):
    if not os.getenv("ARCHMENTOR_NO_BROWSER"):
        try:
            os.startfile(url)
        except OSError:
            print(f"Откройте адрес в браузере вручную — {url}")


def main():
    kernel.SetConsoleTitleW("ArchMentor AI")
    os.chdir(ROOT)
    lock = kernel.CreateMutexW(None, False, "Local\\ArchMentorAI_Servers")
    if not lock:
        raise ctypes.WinError(ctypes.get_last_error())
    if ctypes.get_last_error() == 183:
        print("ArchMentor AI уже запускается…")
        for _ in range(90):
            if (ROOT / "running.port").exists():
                port = int((ROOT / "running.port").read_text())
                url = f"http://{HOST}:{port}"
                if ready(url + "/api/v1/health"):
                    browse(url)
                    return
            time.sleep(1)
        raise RuntimeError("Нет связи с ранее запущенным сервером")
    servers = job()
    print("ArchMentor AI   /   Запуск локального сервера…", flush=True)
    if not available(18080):
        raise RuntimeError(
            "Порт 18080 занят. Закройте программу, которая его использует."
        )
    port = next(p for p in [3000, *range(13000, 13020)] if available(p))
    url = f"http://{HOST}:{port}"
    (ROOT / "running.port").write_text(str(port))
    if not Path(".env").exists():
        Path(".env").write_text(
            "GEMINI_API_KEY=\nADMIN_TOKEN=" + secrets.token_hex(32) + "\n",
            encoding="utf8",
        )
    env = dict(
        os.environ,
        HOSTNAME=HOST,
        PORT=str(port),
        CORS_ORIGIN=url,
        NEXT_TELEMETRY_DISABLED="1",
        NODE_ENV="production",
    )
    for key in (
        "NODE_OPTIONS",
        "NODE_PATH",
        "DATABASE_URL",
        "ADMIN_TOKEN",
        "GEMINI_API_KEY",
        "MOCK_AI",
        "GOOGLE_API_KEY",
        "GOOGLE_GENAI_USE_VERTEXAI",
        "GOOGLE_GEMINI_BASE_URL",
        "GEMINI_MODEL",
        "EMBED_MODEL",
    ):
        env.pop(key, None)
    private = (ROOT / "gemini.bin").is_file()
    api_env = env.copy()
    if private:
        from gemini_access import unlock

        api_env.update(unlock())
        print("Gemini активирован. Для анализа нужен интернет.", flush=True)
    with open("startup.log", "wb") as log:
        opts = {
            "env": env,
            "stdout": log,
            "stderr": subprocess.STDOUT,
            "creationflags": subprocess.CREATE_NO_WINDOW,
        }
        print("Подготовка базы данных…", flush=True)
        new = not (API / "arch.db").exists()
        subprocess.run(
            [PY, "-B", "-X", "utf8", "-m", "alembic", "upgrade", "head"],
            cwd=API,
            check=True,
            **opts,
        )
        if private:
            subprocess.run(
                [PY, "-B", "-X", "utf8", "gemini_access.py"], cwd=API, check=True, **opts
            )
        elif new or not Path("indexed").exists():
            print("Индексация учебных примеров…", flush=True)
            subprocess.run(
                [PY, "-B", "-X", "utf8", "dataset.py", "index"],
                cwd=API,
                check=True,
                **opts,
            )
            Path("indexed").touch()
        print("Запуск сайта и API…", flush=True)
        api = launch(
            servers,
            [
                PY,
                "-B",
                "-X",
                "utf8",
                "-m",
                "uvicorn",
                "main:app",
                "--host",
                HOST,
                "--port",
                "18080",
            ],
            cwd=API,
            **dict(opts, env=api_env),
        )
        web = launch(
            servers, [ROOT / "node.exe", "server.js"], cwd=ROOT / "web", **opts
        )
        for _ in range(90):
            if api.poll() is not None or web.poll() is not None:
                raise RuntimeError("Сервер завершил работу")
            if (
                ready("http://127.0.0.1:18080/api/v1/health")
                and ready(url + "/api/v1/health")
                and ready(url)
            ):
                print(
                    f"Сайт доступен по адресу {url}\nДля остановки закройте это окно.",
                    flush=True,
                )
                browse(url)
                break
            time.sleep(1)
        else:
            raise RuntimeError("Превышено время ожидания запуска")
        while api.poll() is None and web.poll() is None:
            time.sleep(1)
        raise RuntimeError("Один из серверов остановился")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (
        OSError,
        RuntimeError,
        subprocess.SubprocessError,
        StopIteration,
        ValueError,
    ):
        traceback.print_exc()
        print("Журнал запуска:", ROOT / "startup.log")
        if sys.stdin.isatty():
            input("Нажмите Enter для выхода.")
        sys.exit(1)
