"""Check: every mod Lua file compiles as Lua 5.1, and the mod's script rules hold.

Rules (CLAUDE.md, DONE.md, spec 1):
  1. All .lua under config/ and script/ compile with Lua 5.1 (lupa.lua51).
  2. Event/timer callbacks go through the pcall wrappers in apoc3k_core.lua: raw
     calls of add_listener, repeat_callback, repeat_real_callback, callback, watch,
     add_timer or add_time_trigger on any object (core, bm, get_bm(), an alias...) are
     forbidden in other files. Tested in tests/py/test_lint.py.
  3. No tuning numbers outside config/config.lua: numeric literals in script/ files other
     than 0, 1, -1 (and 2 as a divisor or power) are flagged unless the line ends with
     "-- apoc3k:allow-number <reason>".
  4. config/config.lua defines APOC3K_CONFIG with every required key (REQUIRED_CONFIG).
  5. The required files exist.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
errors = []

REQUIRED_FILES = [
    "config/config.lua",
    "script/_lib/mod/apoc3k_core.lua",
]
CORE = "script/_lib/mod/apoc3k_core.lua"
# Any receiver (core, bm, get_bm(), battle_manager, a local alias...): match the method name.
RAW_CALLS = re.compile(r"[:.]\s*(add_listener|repeat_callback|repeat_real_callback|callback|"
                       r"watch|add_timer|add_time_trigger)\s*\(")
NUMBER = re.compile(r"(?<![\w.])(-?(?:0[xX][0-9a-fA-F]+|\d+\.?\d*(?:[eE][-+]?\d+)?|\.\d+))(?![\w.])")
STRINGS = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'')
LONG = re.compile(r"(--)?\[(=*)\[.*?\]\2\]", re.S)
ALLOWED_NUMBERS = {"0", "1", "-1", "2", "0.0", "1.0"}

# Dotted paths that must exist in APOC3K_CONFIG (spec constants, one place).
REQUIRED_CONFIG = [
    "log.enabled", "log.prefix",
    "scale.profile", "scale.profiles.baseline.infantry", "scale.profiles.baseline.cavalry",
    "scale.profiles.stress.infantry", "scale.profiles.stress.cavalry",
    "scale.spacing_mult", "scale.reinforcement_radius_mult",
    "fire.spread_mult", "fire.ignition_mult", "fire.burn_damage_mult",
    "fire.containment_radius", "fire.scan_interval_ms", "fire.ground_morale_mult", "fire.fatigue_mult",
    "fire.containment_morale_bonus", "fire.shock_radius", "fire.extinguish_after_s",
    "fire.extinguish_min_units", "battle.effect_duration_s", "battle.ability_recharge_s",
    "battle.unique_id_base",
    "lethality.melee_damage_mult", "lethality.melee_ap_mult", "lethality.melee_defence_mult",
    "lethality.shield_mult", "lethality.missile_velocity_mult", "lethality.missile_damage_mult",
    "lethality.missile_ap_mult", "lethality.casualty_morale_mult",
    "lethality.cavalry_mass_mult", "lethality.charge_bonus_mult", "lethality.charge_speed_mult",
    "rout.rally_shatter_after_routs", "rout.pursuit_charge_bonus_mult",
    "rout.scan_interval_ms", "rout.pursuit_radius", "rout.melee_defence_mult",
    "rout.armour_mult", "rout.speed_mult", "rout.grid_cell",
    "decapitation.duration_s", "decapitation.melee_defence_mult",
    "decapitation.charge_resist_mult", "decapitation.morale_penalty", "decapitation.retinue_size",
    "ai.general_retreat_distance", "ai.general_retreat_hold_s", "rout.missile_block_mult",
    "fatigue.accumulation_mult", "fatigue.tired_speed", "fatigue.exhausted_speed",
    "fatigue.tired_defence", "fatigue.exhausted_defence", "fatigue.very_tired_speed",
    "fatigue.very_tired_defence",
    "supply.max", "supply.start", "supply.low_level", "supply.hostile_drain_mult",
    "supply.zero_attrition_mult",
    "interdiction.corridor_radius", "interdiction.city_proximity", "interdiction.enemy_search_radius",
    "interdiction.drain_human", "interdiction.drain_ai", "interdiction.movement_mult",
    "interdiction.bfs_max_nodes",
    "devastation.casualty_threshold", "devastation.duration_min", "devastation.duration_max",
    "devastation.replenishment_mult", "devastation.income_mult", "devastation.supply_drain",
    "devastation.big_battle_casualties", "devastation.sack_on_capture", "devastation.raze_duration",
    "devastation.food_mult",
    "seasons.winter_drain_mult", "seasons.winter_movement_mult", "seasons.dry_fire_mult",
    "fervour.resource_key", "fervour.tiers", "fervour.virtual_node_threshold",
    "fervour.devastation_cap_tier", "fervour.drain_base", "fervour.subcultures",
    "ai.winter_supply_threshold", "ai.yt_supply_threshold", "ai.yt_low_fervour",
    "ai.general_retreat_hp", "ai.general_scan_interval_ms", "supply.zero_morale_mult",
    "supply.zero_begin_fatigue_level",
]


def lua51():
    try:
        import lupa.lua51 as l
    except ImportError:
        errors.append("lupa (with Lua 5.1) not installed: python3 -m pip install lupa")
        return None
    return l.LuaRuntime(unpack_returned_tuples=True)


def rule_errors(rel, text):
    """Script rules for one file under script/ (rules 2 and 3 above)."""
    out = []

    def blank(m):  # long comments/strings: keep line count, drop content
        return ("" if m.group(1) else '""') + "\n" * m.group(0).count("\n")

    lines = text.splitlines()
    stripped = LONG.sub(blank, text).splitlines()
    for i, code in enumerate(stripped, 1):
        allow = "apoc3k:allow-number" in (lines[i - 1] if i <= len(lines) else "")
        code = STRINGS.sub('""', code)
        code = code.split("--", 1)[0]
        if rel != CORE and RAW_CALLS.search(code):
            out.append(f"{rel}:{i}: raw callback registration; use apoc3k.listen/every/after")
        if not allow:
            for n in NUMBER.findall(code):
                if n not in ALLOWED_NUMBERS:
                    out.append(f"{rel}:{i}: number {n} outside config.lua")
    return out


def main():
    global errors
    for f in REQUIRED_FILES:
        if not (ROOT / f).exists():
            errors.append(f"missing {f}")

    lua_files = sorted([*ROOT.glob("config/**/*.lua"), *ROOT.glob("script/**/*.lua")])
    rt = lua51()
    if rt is not None:
        compile_ = rt.eval("function(s, n) local f, e = loadstring(s, n) return f ~= nil, e end")
        for p in lua_files:
            rel = p.relative_to(ROOT).as_posix()
            src = p.read_text(encoding="utf-8")
            ok, err = compile_(src, "@" + rel)
            if not ok:
                errors.append(f"{rel}: does not compile as Lua 5.1: {err}")



    for p in lua_files:
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith("script/"):
            errors += rule_errors(rel, p.read_text(encoding="utf-8"))

    if rt is not None and (ROOT / "config/config.lua").exists():
        try:
            rt.execute((ROOT / "config/config.lua").read_text(encoding="utf-8"))
            cfg = rt.globals().APOC3K_CONFIG
            if cfg is None:
                errors.append("config/config.lua does not define APOC3K_CONFIG")
            else:
                for path in REQUIRED_CONFIG:
                    node = cfg
                    for part in path.split("."):
                        node = node[part] if node is not None and not isinstance(node, (int, float, str, bool)) else None
                    if node is None:
                        errors.append(f"config key missing: {path}")
        except Exception as e:  # noqa: BLE001
            errors.append(f"config/config.lua fails to run: {e}")

    if errors:
        print("FAIL")
        for e in errors[:60]:
            print(" -", e)
        if len(errors) > 60:
            print(f" ... and {len(errors) - 60} more")
        sys.exit(1)
    print(f"OK: {len(lua_files)} Lua files compile as 5.1; callback and number rules hold; "
          f"{len(REQUIRED_CONFIG)} config keys present")



if __name__ == "__main__":
    main()
