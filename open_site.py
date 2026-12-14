import subprocess, time, urllib.request, webbrowser, shutil, os
from pathlib import Path
os.chdir(Path(__file__).parent)
home = "http://127.0.0.1:3000"
health = "http://127.0.0.1:8000/api/v1/health"
def ready(url):
    try:
        with urllib.request.urlopen(url,timeout=2) as r:
            return r.status==200
    except OSError:
        return False
jobs=[]
try:
    npm=shutil.which("npm.cmd") or "npm"
    if not ready(health):
        subprocess.run(["uv","run","alembic","upgrade","head"],cwd="apps/api",check=True)
        jobs.append(subprocess.Popen(["uv","run","uvicorn","main:app","--host","127.0.0.1"],cwd="apps/api"))
    if not ready(home):
        if not Path("apps/web/node_modules").exists():
            subprocess.run([npm,"ci"],cwd="apps/web",check=True)
        jobs.append(subprocess.Popen([npm,"run","dev","--","--port","3000"],cwd="apps/web"))
    for _ in range(90):
        if any(j.poll() is not None for j in jobs):
            raise SystemExit("Startup failed")
        if ready(health) and ready(home):
            print(home,flush=True)
            if not os.getenv("ARCHMENTOR_NO_BROWSER"): webbrowser.open(home)
            break
        time.sleep(1)
    else: raise SystemExit("Startup timeout")
    while jobs and all(j.poll() is None for j in jobs): time.sleep(1)
except KeyboardInterrupt:
    pass
finally:
    for j in jobs:
        if j.poll() is None:
            subprocess.run(["taskkill","/PID",str(j.pid),"/T","/F"],capture_output=True)
