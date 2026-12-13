from subprocess import Popen, check_call
from shutil import which
from pathlib import Path
from sys import argv

api, web = Path("apps/api"), Path("apps/web")
npm = which("npm.cmd") or "npm"
def run(folder: Path, *args: str) -> None:
    check_call(args, cwd=folder)

task = argv[1] if len(argv)>1 else "dev"
if not (web/"node_modules").exists():
    run(web,npm,"ci")
if task == "dev":
    run(api,"uv","run","alembic","upgrade","head")
    run(api,"uv","run","python","dataset.py","index")
    server=Popen(["uv","run","uvicorn","main:app","--reload"], cwd=api)
    try:
        run(web,npm,"run","dev")
    finally:
        server.terminate()
elif task.startswith("dataset-"):
    run(api,"uv","run","python","dataset.py",task[8:])
elif task=="test":
    run(api,"uv","run","pytest")
    run(web,npm,"test")
elif task=="lint":
    run(api,"uv","run","ruff","check",".")
    run(api,"uv","run","mypy",".")
    run(web,npm,"run","lint")
elif task=="build":
    run(api,"uv","run","python","export.py")
    run(web,npm,"run","types")
    run(web,npm,"run","build")
else:
    raise SystemExit("Unknown task")
