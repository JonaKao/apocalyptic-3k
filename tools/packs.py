"""The four Steam Workshop packs (specs/split-packs.md): what goes into each.

Every pack works alone and with any of the others, in any load order:
  * db files are assigned by file stem (db/<table>/<stem>.tsv); each belongs to exactly one
    pack, so no two packs write rows to the same table key;
  * scripts that several packs need (the core, the battle helpers and the battle entry
    point) ship byte-identical at the same path, so whichever copy the engine loads is the
    same file;
  * each script pack gets script/_lib/mod/apoc3k_config_<pack>.lua, generated from
    config/config.lua with only that pack's sections. It deep-merges into APOC3K_CONFIG
    and registers the pack in APOC3K_CONFIG.packs, so configs of several packs combine.

    python3 tools/packs.py            # print each pack's contents
"""
import fnmatch
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent

CORE = "script/_lib/mod/apoc3k_core.lua"
BATTLE_COMMON = ["script/battle/mod/apoc3k_battle_common.lua", "script/battle/mod/apocalyptic_battle.lua"]

# Release order (README): 1 to 4.
PACKS = {
    "apoc3k_rout_command": {
        "title": "Apocalyptic 3K: Rout Slaughter & Command Collapse",
        "scripts": [CORE, *BATTLE_COMMON, "script/battle/mod/apoc3k_battle_rout.lua",
                    "script/battle/mod/apoc3k_battle_command.lua"],
        "db": ["apoc3k_rout"],
        "config": ["version", "log", "rout", "decapitation", "ai.general_*"],
    },
    "apoc3k_fire": {
        "title": "Apocalyptic 3K: Devastating Fire",
        "scripts": [CORE, *BATTLE_COMMON, "script/battle/mod/apoc3k_battle_fire.lua"],
        "db": ["apoc3k_fire", "apoc3k_fire_ground"],
        "config": ["version", "log", "fire"],
    },
    "apoc3k_battle_scale": {
        "title": "Apocalyptic 3K: Massive & Lethal Battles",
        "scripts": [],  # DB only: nothing would read a config or core
        "db": ["apoc3k_scale", "apoc3k_lethality", "apoc3k_fatigue", "apoc3k_spacing", "apoc3k_battle"],
        "config": [],
    },
    "apoc3k_supply": {
        "title": "Apocalyptic 3K: Supply, Scorched Earth & Seasons",
        "scripts": [CORE, "script/campaign/mod/apoc3k_campaign_common.lua",
                    "script/campaign/mod/apoc3k_campaign_supply.lua",
                    "script/campaign/mod/apoc3k_campaign_devastation.lua",
                    "script/campaign/mod/apoc3k_campaign_fervour.lua",
                    "script/campaign/mod/apoc3k_campaign_guardrails.lua",
                    "script/campaign/mod/apocalyptic_campaign.lua"],
        "db": ["apoc3k_supply", "apoc3k_supply_line", "apoc3k_devastation", "apoc3k_fervour"],
        "config": ["version", "log", "supply", "interdiction", "devastation", "seasons", "fervour",
                   "ai.winter_*", "ai.yt_*", "ai.weak_*"],
    },
}
ORDER = list(PACKS)


def config_path(name):
    """script/_lib/mod/apoc3k_config_<pack without the apoc3k_ prefix>.lua"""
    return f"script/_lib/mod/apoc3k_config_{name.removeprefix('apoc3k_')}.lua"


def load_config():
    import gen_db  # noqa: E402  (tools/ is on sys.path for callers)
    return gen_db.load_config()


def select_config(name, cfg):
    """The parts of the full config (a dict) that belong to the pack: top-level sections, or
    single keys of a section selected with a pattern such as "ai.general_*"."""
    out = {}
    for pattern in PACKS[name]["config"]:
        section, _, key = pattern.partition(".")
        if section not in cfg:
            raise KeyError(f"{name}: config section {section!r} not in config/config.lua")
        if not key:
            out[section] = cfg[section]
            continue
        keys = [k for k in cfg[section] if fnmatch.fnmatchcase(k, key)]
        if not keys:
            raise KeyError(f"{name}: config pattern {pattern!r} matches nothing")
        out.setdefault(section, {}).update({k: cfg[section][k] for k in keys})
    return out


def _lua(value, indent):
    pad = "\t" * indent
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return repr(value)
    if isinstance(value, str):
        return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if isinstance(value, list):
        if all(not isinstance(v, (dict, list)) for v in value):
            return "{ " + ", ".join(_lua(v, 0) for v in value) + " }"
        return "{\n" + "".join(f"{pad}\t{_lua(v, indent + 1)},\n" for v in value) + pad + "}"
    if isinstance(value, dict):
        if not value:
            return "{}"
        lines = "".join(f"{pad}\t{k} = {_lua(value[k], indent + 1)},\n" for k in sorted(value))
        return "{\n" + lines + pad + "}"
    raise TypeError(f"cannot write {value!r} as Lua")


def config_lua(name, cfg=None):
    """Source of the pack's generated config file."""
    cfg = cfg if cfg is not None else load_config()
    part = select_config(name, cfg)
    part["packs"] = {name: cfg.get("version", "?")}
    return (
        f"-- {name}: generated by build.py from config/config.lua (only this pack's sections).\n"
        "-- Edit config/config.lua and rebuild instead of editing this file.\n"
        "-- Several Apocalyptic 3K packs may be enabled together: each merges its own\n"
        "-- sections into APOC3K_CONFIG, in whatever order the game loads them.\n"
        "APOC3K_CONFIG = APOC3K_CONFIG or {}\n"
        "local function merge(dst, src)\n"
        "\tfor k, v in pairs(src) do\n"
        "\t\tif type(v) == \"table\" and type(dst[k]) == \"table\" and v[1] == nil then\n"
        "\t\t\tmerge(dst[k], v)\n"
        "\t\telse\n"
        "\t\t\tdst[k] = v\n"
        "\t\tend\n"
        "\tend\n"
        "end\n"
        f"merge(APOC3K_CONFIG, {_lua(part, 0)})\n"
    )


def db_files(name, db_dir=None):
    """db/<table>/<stem>.tsv files of the pack."""
    db_dir = db_dir or ROOT / "db"
    stems = set(PACKS[name]["db"])
    return sorted(p for p in db_dir.glob("*/*.tsv") if p.stem in stems)


def script_sources(name, cfg=None):
    """Pack path -> text of every script file of the pack (generated config included)."""
    spec = PACKS[name]
    out = {rel: (ROOT / rel).read_text(encoding="utf-8") for rel in spec["scripts"]}
    if spec["scripts"]:
        out[config_path(name)] = config_lua(name, cfg)
    return out


def tsv_rows(path):
    with open(path, encoding="utf-8") as f:
        return max(sum(1 for _ in f) - 2, 0)


def expected_contents(name, cfg=None):
    """Pack path -> row count for DB tables, None for other files."""
    out = {f"db/{t.parent.name}/{t.stem}": tsv_rows(t) for t in db_files(name)}
    out.update({rel: None for rel in script_sources(name, cfg)})
    return out


def unassigned():
    """db files and scripts that no pack ships (a mistake: they would never reach the game)."""
    stems = {s for p in PACKS.values() for s in p["db"]}
    scripts = {s for p in PACKS.values() for s in p["scripts"]}
    out = [p.relative_to(ROOT).as_posix() for p in sorted((ROOT / "db").glob("*/*.tsv")) if p.stem not in stems]
    out += [p.relative_to(ROOT).as_posix() for p in sorted((ROOT / "script").rglob("*.lua"))
            if p.relative_to(ROOT).as_posix() not in scripts]
    return out


def stage(name, dest, cfg=None):
    """Write the pack's files to dest/ (db/<table>/<stem>.tsv and script/...)."""
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    for tsv in db_files(name):
        out = dest / "db" / tsv.parent.name / tsv.name
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(tsv, out)
    for rel, text in script_sources(name, cfg).items():
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return dest


def list_pack(rp, path):
    """Path -> RPFM file type of every file in a built pack (rp: an open rpfm_client.Rpfm)."""
    p = rp.call("pack.open", paths=[str(path)])
    try:
        files, off = {}, 0
        while True:
            fl = rp.call("files.list", source={"pack": p["key"]}, offset=off, limit=5000)
            for f in fl["files"]:
                files[f["path"]] = f.get("file_type")
            off += len(fl["files"])
            if off >= fl["total"] or not fl["files"]:
                break
        return p, files
    except Exception:
        rp.call("pack.close", pack=p["key"])
        raise


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    for n in ORDER:
        print(f"{n}:")
        for path, rows in expected_contents(n).items():
            print(f"  {path}" + (f"  ({rows} rows)" if rows is not None else ""))
