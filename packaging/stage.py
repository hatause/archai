import os
import shutil
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
os.chdir(root)
dist = Path(sys.argv[1]).resolve()


def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


for name in subprocess.check_output(
    ["git", "ls-files", "dataset", "apps/api"], text=True
).splitlines():
    p = Path(name)
    if (
        name.startswith(
            (
                "dataset/items/",
                "dataset/rubrics/",
                "apps/api/migrations/",
                "apps/api/prompts/",
            )
        )
        or name in ("dataset/metadata.json", "apps/api/alembic.ini")
        or (
            p.parent == Path("apps/api")
            and p.suffix == ".py"
            and p.stem not in {"e2e_server", "export", "seed"}
        )
    ):
        copy(p, dist / p)
web = Path("apps/web/.next")
shutil.copytree(web / "standalone", dist / "web")
shutil.copytree(web / "static", dist / "web/.next/static")
copy(shutil.which("node.exe"), dist / "node.exe")
for dll in [
    "msvcp140",
    "msvcp140_1",
    "msvcp140_2",
    "concrt140",
    "vcruntime140",
    "vcruntime140_1",
]:
    src = Path(os.environ["SystemRoot"]) / "System32" / (dll + ".dll")
    copy(src, dist / src.name)
    copy(src, dist / "python" / src.name)
for p in dist.rglob("*"):
    if p.name.startswith(".env") or p.suffix in {".db", ".sqlite", ".pdf"}:
        raise ValueError(p)
