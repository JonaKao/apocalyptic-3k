"""Shared check helpers: hidden self-target abilities used as battle "effect bundles".

check_hidden_ability(key, duration_s, stats, ...) verifies that the mod defines the ability
in every table it needs, that it is invisible and harmless to orders, and that every land
unit has it. Returns a list of error strings.
"""
import csv
import sys
import glob
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
V = ROOT / "vanilla" / "db"
DB = ROOT / "db"
csv.field_size_limit(10 ** 8)


def read(folder):
    rows = []
    for f in sorted(glob.glob(str(folder / "*.tsv"))):
        with open(f, encoding="utf-8", newline="") as fh:
            data = list(csv.reader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))
        rows += [dict(zip(data[0], r)) for r in data[2:]]
    return rows


def f(v):
    return float(v)


def _neutral():
    sys.path.insert(0, str(ROOT / "tools"))
    from dbgen import abilities
    return abilities


def same(a, b):
    try:
        return abs(float(a) - float(b)) <= 1e-4
    except (TypeError, ValueError):
        return str(a) == str(b)


def check_hidden_ability(key, duration_s, stats, auto_deactivate=(), invalid_usage=(),
                         fatigue_ratio=None, recharge_s=None):
    """stats: {(stat, how): value}"""
    e = []
    ua = {r["key"]: r for r in read(DB / "unit_abilities_tables")}
    usa = {r["key"]: r for r in read(DB / "unit_special_abilities_tables")}
    ph = {r["id"]: r for r in read(DB / "special_ability_phases_tables")}
    if key not in ua:
        return [f"{key}: no unit_abilities row"]
    if key not in usa:
        return [f"{key}: no unit_special_abilities row"]
    a, s = ua[key], usa[key]
    ab = _neutral()
    # No behaviour may leak from the template: every listed column must be neutral.
    for c, v in ab.NEUTRAL_ABILITY.items():
        if not same(a.get(c, ""), v):
            e.append(f"{key}: unit_abilities.{c}={a.get(c)!r}, expected {v!r}")
    for c, v in ab.NEUTRAL_SPECIAL.items():
        if not same(s.get(c, ""), v):
            e.append(f"{key}: unit_special_abilities.{c}={s.get(c)!r}, expected {v!r}")
    for c in ab.BLANK_SPECIAL:
        if s.get(c, "") != "":
            e.append(f"{key}: unit_special_abilities.{c}={s.get(c)!r} must be blank")
    if a["is_hidden_in_ui"] != "true" or a["requires_effect_enabling"] != "false":
        e.append(f"{key}: unit_abilities must be hidden and need no enabling effect")
    if a.get("is_hidden_in_custom_battle_selection") != "true":
        e.append(f"{key}: must be hidden in custom battle selection")
    want = {"affect_self": "true", "target_self": "true", "target_friends": "false",
            "target_enemies": "false", "target_ground": "false", "clear_current_order": "false",
            "passive": "false", "num_uses": "-1", "voiceover_state": "", "ai_usage": "",
            "activated_projectile": "", "bombardment": "", "spawned_unit": "", "vortex": ""}
    for c, v in want.items():
        if s.get(c, "") != v:
            e.append(f"{key}: unit_special_abilities.{c}={s.get(c)!r}, expected {v!r}")
    if abs(f(s["active_time"]) - duration_s) > 1e-3:
        e.append(f"{key}: active_time {s['active_time']}, expected {duration_s}")
    if recharge_s is not None and abs(f(s["recharge_time"]) - recharge_s) > 1e-3:
        e.append(f"{key}: recharge_time {s['recharge_time']}, expected {recharge_s}")
    ids = [r["unique_id"] for r in read(V / "unit_special_abilities_tables")]
    if s["unique_id"] in ids:
        e.append(f"{key}: unique_id {s['unique_id']} collides with a vanilla ability")
    links = [r for r in read(DB / "special_ability_to_special_ability_phase_junctions_tables")
             if r["special_ability"] == key]
    if len(links) != 1 or links[0]["phase"] not in ph:
        e.append(f"{key}: needs exactly one phase link to a mod phase")
        return e
    p = ph[links[0]["phase"]]
    for c, v in ab.NEUTRAL_PHASE.items():
        if c == "fatigue_change_ratio":
            continue
        if not same(p.get(c, ""), v):
            e.append(f"{key}: phase {c}={p.get(c)!r}, expected {v!r}")
    # Written out here (not taken from the generator) so a wrong generator constant fails:
    critical_phase = {"cant_move": "false", "unbreakable": "false", "freeze_fatigue": "false",
                      "resurrect": "false", "requested_stance": "", "damage_amount": "0",
                      "heal_amount": "0", "affects_enemies": "false"}
    for c, v in critical_phase.items():
        if p.get(c, "") != v:
            e.append(f"{key}: phase {c}={p.get(c)!r} must be {v!r} (no side effects)")
    if a.get("is_unit_upgrade") != "false" or s.get("clear_current_order") != "false":
        e.append(f"{key}: must not be a unit upgrade or clear the unit's orders")
    if p["is_hidden_in_ui"] != "true":
        e.append(f"{key}: phase must be hidden in UI")
    if abs(f(p["duration"]) - duration_s) > 1e-3:
        e.append(f"{key}: phase duration {p['duration']}, expected {duration_s}")
    if fatigue_ratio is None and not same(p["fatigue_change_ratio"], 0.0):
        e.append(f"{key}: fatigue_change_ratio must be 0, got {p['fatigue_change_ratio']}")
    if fatigue_ratio is not None and abs(f(p["fatigue_change_ratio"]) - fatigue_ratio) > 1e-3:
        e.append(f"{key}: fatigue_change_ratio {p['fatigue_change_ratio']}, expected {fatigue_ratio}")
    got = {(r["stat"], r["how"]): f(r["value"]) for r in read(DB / "special_ability_phase_stat_effects_tables")
           if r["phase"] == p["id"]}
    if set(got) != set(stats):
        e.append(f"{key}: stat effects {sorted(got)}, expected {sorted(stats)}")
    for k, v in stats.items():
        if k in got and abs(got[k] - v) > 1e-3:
            e.append(f"{key}: {k} = {got[k]}, expected {v}")
    ad = {r["deactivate_flag"] for r in read(DB / "special_ability_to_auto_deactivate_flags_tables")
          if r["special_ability"] == key}
    if ad != set(auto_deactivate):
        e.append(f"{key}: auto-deactivate flags {sorted(ad)}, expected {sorted(auto_deactivate)}")
    iu = {r["invalid_usage_flag"] for r in read(DB / "special_ability_to_invalid_usage_flags_tables")
          if r["special_ability"] == key}
    if iu != set(invalid_usage):
        e.append(f"{key}: invalid-usage flags {sorted(iu)}, expected {sorted(invalid_usage)}")
    units = {r["key"] for r in read(V / "land_units_tables")}
    have = {r["land_unit"] for r in read(DB / "land_units_to_unit_abilites_junctions_tables")
            if r["ability"] == key}
    missing = units - have
    if missing:
        e.append(f"{key}: {len(missing)} land units lack the ability, e.g. {sorted(missing)[0]}")
    return e
