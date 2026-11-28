"""Extract vanilla Three Kingdoms data into vanilla/ (read-only on the game's packs).

    python3 tools/extract_vanilla.py          # extract everything missing
    python3 tools/extract_vanilla.py --force  # re-extract

Writes:
    vanilla/db/<table>/<file>.tsv     every DB table of database.pack, as RPFM TSV
    vanilla/script/...                every Lua script of the game's data packs
    vanilla/api/exe_identifiers.txt   identifier strings of Three_Kingdoms.exe (API discovery)
    vanilla/manifest.json             what was extracted, from which pack, table versions
Never saves or modifies a game pack.
"""
import json
import pathlib
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rpfm_client import GAME_DIR, GAME_KEY, ROOT, Rpfm  # noqa: E402

OUT = ROOT / "vanilla"
# Packs scanned for scripts. Localisation, audio, models, terrain etc. are skipped.
SCRIPT_PACKS = ["boot.pack", "data.pack", "data_bl.pack", "data_dlc06.pack", "data_dlc07.pack",
                "data_ep.pack", "data_mh.pack", "data_yt.pack", "data_yt_bl.pack"]


def list_all(r, key, prefix):
    out, off = [], 0
    while True:
        fl = r.call("files.list", source={"pack": key}, path_prefix=prefix, offset=off, limit=5000)
        out += [f["path"] for f in fl["files"]]
        off += len(fl["files"])
        if off >= fl["total"] or not fl["files"]:
            return out


def exe_identifiers():
    """Identifier-like strings in the game exe: Lua API and event names the engine registers."""
    import re
    data = (GAME_DIR / "Three_Kingdoms.exe").read_bytes()
    words = sorted(set(m.decode() for m in re.findall(rb"[A-Za-z][A-Za-z0-9_]{3,60}", data)))
    (OUT / "api").mkdir(parents=True, exist_ok=True)
    (OUT / "api" / "exe_identifiers.txt").write_text("\n".join(words), encoding="utf-8")
    print(f"exe: {len(words)} identifiers")


def main(force=False):
    manifest_path = OUT / "manifest.json"
    if manifest_path.exists() and not force:
        if not (OUT / "api" / "exe_identifiers.txt").exists():
            exe_identifiers()
        print("vanilla/ already extracted (use --force to redo)")
        return
    if force and OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {"game_dir": str(GAME_DIR), "db": {}, "scripts": {}}
    with Rpfm(timeout=1800) as r:
        r.job("session.set_game", game=GAME_KEY, rebuild_dependencies=False)
        if not r.call("session.status")["schema_loaded"]:
            r.job("schema.update")

        p = r.call("pack.open", paths=[str(GAME_DIR / "data" / "database.pack")], lazy_loading=True)
        db_files = list_all(r, p["key"], "db/")
        res = r.call("files.extract", source={"pack": p["key"]}, paths=["db"],
                     destination=str(OUT), as_tsv=True)
        print(f"database.pack: {len(db_files)} tables -> {len(res['extracted'])} files")
        for f in db_files:
            table = f.split("/")[1]
            manifest["db"].setdefault(table, []).append(f)
        r.call("pack.close", pack=p["key"])

        for name in SCRIPT_PACKS:
            path = GAME_DIR / "data" / name
            if not path.exists():
                continue
            p = r.call("pack.open", paths=[str(path)], lazy_loading=True)
            scripts = list_all(r, p["key"], "script/")
            if scripts:
                r.call("files.extract", source={"pack": p["key"]}, paths=["script"],
                       destination=str(OUT))
                for s in scripts:
                    manifest["scripts"][s] = name  # later packs override earlier ones
            print(f"{name}: {len(scripts)} script files")
            r.call("pack.close", pack=p["key"])
    exe_identifiers()
    manifest_path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print(f"done: {len(manifest['db'])} tables, {len(manifest['scripts'])} scripts in {OUT}")


if __name__ == "__main__":
    main(force="--force" in sys.argv)
