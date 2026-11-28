"""Build the mod: regenerate db/ from config, then pack everything into
dist/apocalyptic_3k.pack with the RPFM server.

    python3 build.py

Pack layout:
    db/<table>/<name>                      from db/<table>/<name>.tsv (imported as DB tables)
    script/...                             every file under script/
    script/_lib/mod/apoc3k_config.lua      from config/config.lua
Never touches the game folder (install.py does that).
"""
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))

PACK_NAME = "apocalyptic_3k.pack"
PACK = ROOT / "dist" / PACK_NAME
STAGE = ROOT / "dist" / "stage"
CONFIG_IN_PACK = "script/_lib/mod/apoc3k_config.lua"


def tsv_rows(path):
    with open(path, encoding="utf-8") as f:
        return max(sum(1 for _ in f) - 2, 0)


def expected_contents():
    """Pack path -> row count for DB tables, None for other files."""
    out = {}
    for tsv in sorted((ROOT / "db").glob("*/*.tsv")):
        out[f"db/{tsv.parent.name}/{tsv.stem}"] = tsv_rows(tsv)
    for f in sorted((ROOT / "script").rglob("*")):
        if f.is_file():
            out[f.relative_to(ROOT).as_posix()] = None
    out[CONFIG_IN_PACK] = None
    return out


def stage():
    if STAGE.exists():
        shutil.rmtree(STAGE)
    (STAGE / "db").mkdir(parents=True)
    if (ROOT / "db").exists():
        shutil.copytree(ROOT / "db", STAGE / "db", dirs_exist_ok=True)
    shutil.copytree(ROOT / "script", STAGE / "script")
    cfg = STAGE / CONFIG_IN_PACK
    cfg.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "config" / "config.lua", cfg)


def build():
    import gen_db
    from rpfm_client import GAME_KEY, Rpfm

    gen_db.main()
    stage()
    PACK.parent.mkdir(parents=True, exist_ok=True)
    if PACK.exists():
        PACK.unlink()
    with Rpfm() as r:
        r.job("session.set_game", game=GAME_KEY, rebuild_dependencies=False)
        p = r.call("pack.new", name=PACK_NAME)
        try:
            folders = [STAGE / "script"]
            if any((STAGE / "db").iterdir()):
                folders.insert(0, STAGE / "db")
            res = r.call("files.add_from_disk", pack=p["key"], paths=[str(f) for f in folders],
                         include_base_folder=True)
            if res.get("not_added") or res.get("error"):
                raise SystemExit(f"RPFM could not add files: {res.get('not_added')} {res.get('error')}")
            r.call("pack.save", pack=p["key"], path=str(PACK))
        finally:
            r.call("pack.close", pack=p["key"])
    print(f"built {PACK.relative_to(ROOT)} ({PACK.stat().st_size} bytes, "
          f"{len(res['added'])} files)")


if __name__ == "__main__":
    build()
