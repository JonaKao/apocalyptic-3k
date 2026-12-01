"""Build the mod's four Steam Workshop packs: regenerate db/ from config, then pack each
pack's files (tools/packs.py) into dist/<pack>.pack with the RPFM server.

    python3 build.py                  # all four packs
    python3 build.py --pack apoc3k_fire

Pack layout:
    db/<table>/<stem>                           the pack's db/<table>/<stem>.tsv (DB tables)
    script/...                                  the pack's scripts
    script/_lib/mod/apoc3k_config_<pack>.lua    its part of config/config.lua
Staged files go to dist/stage/<pack>/. Never touches the game folder (install.py does that).
"""
import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))

import packs  # noqa: E402

DIST = ROOT / "dist"
OLD_PACK = "apocalyptic_3k.pack"  # the single pack before the split


def pack_path(name):
    return DIST / f"{name}.pack"


def stage_dir(name):
    return DIST / "stage" / name


def build_one(r, name, cfg):
    stage = packs.stage(name, stage_dir(name), cfg)
    out = pack_path(name)
    if out.exists():
        out.unlink()
    p = r.call("pack.new", name=out.name)
    try:
        folders = [stage / d for d in ("db", "script") if (stage / d).exists()]
        res = r.call("files.add_from_disk", pack=p["key"], paths=[str(f) for f in folders],
                     include_base_folder=True)
        if res.get("not_added") or res.get("error"):
            raise SystemExit(f"{name}: RPFM could not add files: {res.get('not_added')} {res.get('error')}")
        r.call("pack.save", pack=p["key"], path=str(out))
    finally:
        r.call("pack.close", pack=p["key"])
    print(f"built {out.relative_to(ROOT)} ({out.stat().st_size} bytes, {len(res['added'])} files)")


def build(names=None):
    import gen_db
    from rpfm_client import GAME_KEY, Rpfm

    names = names or packs.ORDER
    gen_db.main()
    missing = packs.unassigned()
    if missing:
        raise SystemExit(f"files in no pack (add them to tools/packs.py): {missing}")
    cfg = packs.load_config()
    DIST.mkdir(exist_ok=True)
    if (DIST / OLD_PACK).exists():
        (DIST / OLD_PACK).unlink()
    with Rpfm() as r:
        r.job("session.set_game", game=GAME_KEY, rebuild_dependencies=False)
        for name in names:
            build_one(r, name, cfg)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pack", choices=packs.ORDER, help="build only this pack")
    a = ap.parse_args()
    build([a.pack] if a.pack else None)


if __name__ == "__main__":
    main()
