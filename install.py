"""Copy the built packs into the game's data folder (or remove them).

    python3 install.py                     # copy all four dist/<pack>.pack into <game>/data/
    python3 install.py --pack apoc3k_fire  # only that one
    python3 install.py --uninstall         # delete all four (and the old apocalyptic_3k.pack)
    python3 install.py --uninstall --pack apoc3k_fire

Only ever writes or deletes <game>/data/<pack>.pack for the mod's own packs, plus the old
single-pack apocalyptic_3k.pack, which it always removes (it would collide with the four).
Set APOC3K_GAME_DIR if the game is not in the default Steam folder. After installing, start
the game launcher, open the Mods tab, tick the apoc3k_ packs you want and press Play.
"""
import argparse
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import packs  # noqa: E402
from build import OLD_PACK, pack_path  # noqa: E402
from rpfm_client import GAME_DIR  # noqa: E402

DATA = GAME_DIR / "data"


def remove(path):
    if path.exists():
        path.unlink()
        print(f"removed {path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pack", choices=packs.ORDER, help="only this pack")
    ap.add_argument("--uninstall", action="store_true", help="remove instead of install")
    a = ap.parse_args()
    if not (GAME_DIR / "Three_Kingdoms.exe").exists():
        sys.exit(f"game not found at {GAME_DIR} (set APOC3K_GAME_DIR)")
    names = [a.pack] if a.pack else packs.ORDER
    remove(DATA / OLD_PACK)
    if a.uninstall:
        for n in names:
            remove(DATA / f"{n}.pack")
        return
    missing = [n for n in names if not pack_path(n).exists()]
    if missing:
        sys.exit(f"not built: {missing}: run python3 build.py first")
    for n in names:
        try:
            shutil.copyfile(pack_path(n), DATA / f"{n}.pack")
        except PermissionError:
            sys.exit(f"cannot write {DATA / (n + '.pack')}: close the game and its launcher, then retry")
        print(f"installed {DATA / (n + '.pack')}")
    print("Next: start the game launcher, Mods tab, tick the apoc3k_ packs, Play.")


if __name__ == "__main__":
    main()
