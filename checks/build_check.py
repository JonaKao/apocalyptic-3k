"""Check: build.py produces dist/apocalyptic_3k.pack, and the pack holds exactly the mod's
files: every db/<table>/<name>.tsv as a DB table with the same row count, every Lua file
under script/, and config/config.lua as script/_lib/mod/apoc3k_config.lua.
"""
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

r = subprocess.run([sys.executable, str(ROOT / "build.py")], cwd=ROOT,
                   capture_output=True, text=True)
if r.returncode != 0:
    print("FAIL: build.py exited", r.returncode)
    print((r.stdout + r.stderr)[-3000:])
    sys.exit(1)

from build import PACK, expected_contents  # noqa: E402
from rpfm_client import Rpfm  # noqa: E402

errors = []
if not PACK.exists():
    errors.append(f"{PACK} not created")
else:
    expected = expected_contents()
    with Rpfm() as rp:
        rp.job("session.set_game", game="three_kingdoms", rebuild_dependencies=False)
        p = rp.call("pack.open", paths=[str(PACK)])
        try:
            if p["pack_type"] != "Mod":
                errors.append(f"pack type is {p['pack_type']}, expected Mod")
            files = {}
            off = 0
            while True:
                fl = rp.call("files.list", source={"pack": p["key"]}, offset=off, limit=5000)
                for f in fl["files"]:
                    files[f["path"]] = f.get("file_type")
                off += len(fl["files"])
                if off >= fl["total"] or not fl["files"]:
                    break
            missing = sorted(set(expected) - set(files))
            extra = sorted(set(files) - set(expected))
            if missing:
                errors.append(f"missing in pack: {missing}")
            if extra:
                errors.append(f"unexpected in pack: {extra}")
            for path, rows in expected.items():
                if rows is None or path not in files:
                    continue
                if files[path] != "DB":
                    errors.append(f"{path} is {files[path]}, not a DB table")
                    continue
                info = rp.call("table.info", file={"source": {"pack": p["key"]}, "path": path})
                if info["row_count"] != rows:
                    errors.append(f"{path}: {info['row_count']} rows in pack, {rows} in TSV")
        finally:
            rp.call("pack.close", pack=p["key"])

if errors:
    print("FAIL")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print(f"OK: {PACK.name} built with {len(expected)} files "
      f"({sum(1 for v in expected.values() if v is not None)} tables)")
