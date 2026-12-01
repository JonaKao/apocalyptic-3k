"""Check: build.py produces the four Workshop packs dist/<pack>.pack (tools/packs.py), and each
holds exactly its files: every db/<table>/<stem>.tsv of the pack as a DB table with the same
row count, its scripts, and its generated script/_lib/mod/apoc3k_config_<pack>.lua.
Every db file and script belongs to some pack, and the old single pack is gone from dist/.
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

import packs  # noqa: E402
from build import DIST, OLD_PACK, pack_path  # noqa: E402
from rpfm_client import Rpfm  # noqa: E402

errors = []
if packs.unassigned():
    errors.append(f"files in no pack: {packs.unassigned()}")
if (DIST / OLD_PACK).exists():
    errors.append(f"old {OLD_PACK} still in dist/")
cfg = packs.load_config()
summary = []
with Rpfm() as rp:
    rp.job("session.set_game", game="three_kingdoms", rebuild_dependencies=False)
    for name in packs.ORDER:
        path = pack_path(name)
        if not path.exists():
            errors.append(f"{path.name} not created")
            continue
        expected = packs.expected_contents(name, cfg)
        p, files = packs.list_pack(rp, path)
        try:
            if p["pack_type"] != "Mod":
                errors.append(f"{name}: pack type is {p['pack_type']}, expected Mod")
            missing = sorted(set(expected) - set(files))
            extra = sorted(set(files) - set(expected))
            if missing:
                errors.append(f"{name}: missing in pack: {missing}")
            if extra:
                errors.append(f"{name}: unexpected in pack: {extra}")
            for fpath, rows in expected.items():
                if rows is None or fpath not in files:
                    continue
                if files[fpath] != "DB":
                    errors.append(f"{name}: {fpath} is {files[fpath]}, not a DB table")
                    continue
                info = rp.call("table.info", file={"source": {"pack": p["key"]}, "path": fpath})
                if info["row_count"] != rows:
                    errors.append(f"{name}: {fpath}: {info['row_count']} rows in pack, {rows} in TSV")
        finally:
            rp.call("pack.close", pack=p["key"])
        summary.append(f"{name} {len(expected)} files ({sum(1 for v in expected.values() if v is not None)} tables)")

if errors:
    print("FAIL")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("OK: built " + "; ".join(summary))
