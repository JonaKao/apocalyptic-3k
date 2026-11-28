"""F1 check: toolchain present, vanilla data extracted, and every name the spec relies on
has been verified in docs/schema-notes.md against the real game data.

schema-notes.md must contain a markdown table whose rows look like:
| <spec item> | <status> | <kind> | <real name> | <evidence> |
status: confirmed | substituted | absent
kind:   table | column | kv | db_key | event | api | script
For confirmed/substituted rows the real name is verified to exist:
  table  -> vanilla/db/<name>/
  column -> "<table>.<column>" is in the header row of vanilla/db/<table>/*.tsv
  kv     -> "<table>.<key>" is a key row in vanilla/db/<table>/*.tsv
  db_key -> "<table>.<key>" is the first-column value of a row in that table
  event  -> appears quoted in CA's scripts, or in the exe identifier list
  api    -> appears as ":<name>(" in CA's scripts, or in the exe identifier list
  script -> a path under vanilla/script/
"""
import importlib.util
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
V = ROOT / "vanilla"
errors = []

REQUIRED = [
    # spec item ids that must each have a row (first column starts with the id)
    "land_units_templates_tables", "num_composed_entities", "unit size multiplier",
    "formation spacing", "reinforcement radius", "reinforcement timer",
    "_kv_rules", "fire spread", "fire ignition", "ground flammability", "fire morale",
    "melee_weapons_tables", "battle_entities_tables", "projectiles_tables",
    "cavalry mass", "charge_bonus", "rally threshold", "pursuit speed",
    "fatigue rates", "fatigue thresholds", "unit_fatigue_effects",
    "army supplies", "supply max", "hostile supply drain", "zero-supply attrition",
    "seasons_tables", "winter supply drain", "cai_variables_tables",
    "effect_bundles_tables", "effect_bundles_to_effects_junctions_tables",
    "region effect bundle api", "force effect bundle api",
    "3k_dlc04_fervor", "pooled_resource_manager", "yt subculture main", "yt subculture dlc04",
    "CharacterTurnStart", "CharacterFinishedMovingEvent", "BattleCompleted",
    "FactionTurnStart", "sack event", "raze event",
    "adjacent_region_list", "region_list", "is_human", "army position",
    "current season", "battle_manager", "battle timer", "unit is_in_melee",
    "unit is_routing", "unit position", "building fire api", "battle unit effect mechanism",
    "general death detection", "retinue mapping", "ai general move order",
    "campaign move order", "campaign stance change", "lua log file", "cm:model", "core add_listener", "core is_battle", "battle one-shot timer",
    "mod constructor in battle",
    "column ",
]

if not (ROOT / "tools/rpfm/bin/rpfm_server.exe").exists():
    errors.append("tools/rpfm/bin/rpfm_server.exe missing (download RPFM, see README)")
if importlib.util.find_spec("lupa") is None:
    errors.append("python package lupa not installed")
manifest = V / "manifest.json"
if not manifest.exists():
    errors.append("vanilla/manifest.json missing: run python3 tools/extract_vanilla.py")
    m = {"db": {}, "scripts": {}}
else:
    m = json.loads(manifest.read_text(encoding="utf-8"))
    if len(m["db"]) < 1000:
        errors.append(f"only {len(m['db'])} vanilla tables extracted")
    if len(m["scripts"]) < 1000:
        errors.append(f"only {len(m['scripts'])} vanilla scripts extracted")

exe_ids = set()
ids_file = V / "api" / "exe_identifiers.txt"
if ids_file.exists():
    exe_ids = set(ids_file.read_text(encoding="utf-8").split())
else:
    errors.append("vanilla/api/exe_identifiers.txt missing: run python3 tools/extract_vanilla.py")

_script_text = None


def script_text():
    global _script_text
    if _script_text is None:
        parts = []
        for p in (V / "script").rglob("*.lua"):
            parts.append(p.read_text(encoding="utf-8", errors="replace"))
        _script_text = "\n".join(parts)
    return _script_text


def first_col(table):
    keys = set()
    for f in (V / "db" / table).glob("*.tsv"):
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines()[2:]:
            keys.add(line.split("\t", 1)[0])
    return keys


def header(table):
    cols = set()
    for f in (V / "db" / table).glob("*.tsv"):
        lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
        if lines:
            cols.update(lines[0].split("	"))
    return cols


def exists(kind, name):
    if kind == "column":
        if "." not in name:
            return False
        table, col = name.split(".", 1)
        return col in header(table)
    if kind == "table":
        return (V / "db" / name).is_dir()
    if kind in ("kv", "db_key"):
        if "." not in name:
            return False
        table, key = name.split(".", 1)
        return key in first_col(table)
    if kind == "event":
        return f'"{name}"' in script_text() or name in exe_ids
    if kind == "api":
        return f":{name}(" in script_text() or name in exe_ids
    if kind == "script":
        return (V / "script" / name).exists()
    return False


notes = ROOT / "docs" / "schema-notes.md"
rows = {}
if not notes.exists():
    errors.append("docs/schema-notes.md missing")
else:
    for line in notes.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and cells[1] in ("confirmed", "substituted", "absent"):
            item, status, kind, names = cells[0], cells[1], cells[2], cells[3]
            rows[item] = (status, kind, names, cells[4])
    for req in REQUIRED:
        match = [k for k in rows if k.lower().startswith(req.lower())]
        if not match:
            errors.append(f"schema-notes has no row for '{req}'")
    for item, (status, kind, names, evidence) in rows.items():
        if status == "absent":
            if not evidence:
                errors.append(f"'{item}' marked absent without explanation")
            continue
        if kind not in ("table", "column", "kv", "db_key", "event", "api", "script"):
            errors.append(f"'{item}': unknown kind '{kind}'")
            continue
        if not evidence:
            errors.append(f"'{item}': no evidence given")
        for name in re.split(r"[,;]\s*", names.strip("` ")):
            name = name.strip("` ")
            if name and V.exists() and not exists(kind, name):
                errors.append(f"'{item}': {kind} '{name}' not found in vanilla data")

if errors:
    print("FAIL")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print(f"OK: toolchain present, {len(m['db'])} tables / {len(m['scripts'])} scripts extracted, "
      f"{len(rows)} spec names verified")
