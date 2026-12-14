"""Build a private CPython runtime from the build host's standard library."""

import shutil
import sys
import zipfile
from pathlib import Path

base = Path(sys.base_prefix)
assert sys.version_info[:2] == (3, 13) and sys.maxsize > 2**32
dest = Path(sys.argv[1])
dest.mkdir(parents=True, exist_ok=True)
for name in [
    "python.exe",
    "pythonw.exe",
    "python3.dll",
    "python313.dll",
    "LICENSE.txt",
    "vcruntime140.dll",
    "vcruntime140_1.dll",
]:
    shutil.copy2(base / name, dest)
for f in (base / "DLLs").iterdir():
    if f.suffix in (".dll", ".pyd") and not f.name.startswith(
        ("_tk", "tk", "tcl", "_test", "_ctypes_test")
    ):
        shutil.copy2(f, dest)
with zipfile.ZipFile(dest / "python313.zip", "w") as out:
    for f in (base / "Lib").rglob("*.py"):
        rel = f.relative_to(base / "Lib")
        if rel.parts[0] not in (
            "site-packages",
            "test",
            "tkinter",
            "idlelib",
            "turtledemo",
            "ensurepip",
            "venv",
        ) and not rel.name.startswith("sitecustomize"):
            out.write(f, rel)
    for folder in {Path(x).parent for x in out.namelist()}:
        init = (folder / "__init__.py").as_posix()
        if folder.parts and init not in out.namelist():
            out.writestr(init, b"")
(dest / "python313._pth").write_text("python313.zip\n.\npackages\n../apps/api\n")
