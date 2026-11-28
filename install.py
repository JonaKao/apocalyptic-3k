"""Copy the built mod into the game's data folder (or remove it).

    python3 install.py              # copy dist/apocalyptic_3k.pack into <game>/data/
    python3 install.py --uninstall  # delete <game>/data/apocalyptic_3k.pack

Only ever writes or deletes that one file. Set APOC3K_GAME_DIR if the game is not in the
default Steam folder. After installing, start the game launcher, open the Mods tab, tick
"apocalyptic_3k" and press Play.
"""
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from build import PACK, PACK_NAME  # noqa: E402
from rpfm_client import GAME_DIR  # noqa: E402

TARGET = GAME_DIR / "data" / PACK_NAME


def main():
    if not (GAME_DIR / "Three_Kingdoms.exe").exists():
        sys.exit(f"game not found at {GAME_DIR} (set APOC3K_GAME_DIR)")
    if "--uninstall" in sys.argv:
        if TARGET.exists():
            TARGET.unlink()
            print(f"removed {TARGET}")
        else:
            print("not installed")
        return
    if not PACK.exists():
        sys.exit("dist/apocalyptic_3k.pack missing: run python3 build.py first")
    shutil.copyfile(PACK, TARGET)
    print(f"installed {TARGET}")
    print("Next: start the game launcher, Mods tab, tick 'apocalyptic_3k', Play.")


if __name__ == "__main__":
    main()
