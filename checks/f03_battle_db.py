"""F3 check: the battle DB overrides (Modules 1, 3, 6) equal vanilla x config/config.lua.

Recomputes every expected value from vanilla/ and the config on its own (it does not use
the generators), then compares with the generated rows in db/:

Module 1  land_units_templates num_composed_entities x scale profile (infantry: inf_melee /
          inf_ranged; cavalry: category cavalry except class com; scaled rows only),
          hp_pool in proportion; unit_spacings *_horizontal / *_vertical x spacing_mult;
          campaign_variables reinforcement_radius x reinforcement_radius_mult
Module 3  melee_weapons damage / ap_damage; land_units melee_defence (all), charge_bonus
          (cavalry); unit_shield_types missile_block_chance / shield_defence_value;
          projectiles (arrow, artillery, javelin, sling, axe) muzzle_velocity / damage /
          ap_damage; _kv_morale recent_ / extended_casualties_* ; mount battle entities
          mass / charge_speed
Module 6  _kv_fatigue charging / combat / running / shooting (and *_historical_mode) x
          accumulation_mult; unit_fatigue_effects Tired / Exhausted speed and defence
Army structure (3 generals x 6 units, spec 1): no override of retinue / force-type tables
          or of campaign_variables base_force_retinues_deployable_per_turn.
Every override row must differ from vanilla only in the columns its rule changes.
"""
import csv
import glob
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
V = ROOT / "vanilla" / "db"
DB = ROOT / "db"
sys.path.insert(0, str(ROOT / "tools"))
from gen_db import load_config  # noqa: E402  (config only)

csv.field_size_limit(10 ** 8)
errors = []
cfg = load_config()


# Files written by the F3 generators (tools/dbgen/battle.py). Other features add their own
# files to some of the same tables (e.g. F5 rally rules in _kv_morale_tables); those rows are
# verified by their own checks, and validate_db.py forbids two mod files overriding one key.
F3_FILES = ("apoc3k_scale", "apoc3k_spacing", "apoc3k_lethality", "apoc3k_fatigue", "apoc3k_battle")


def read(folder, only=None):
    rows = []
    for f in sorted(glob.glob(str(folder / "*.tsv"))):
        if only is not None and pathlib.Path(f).stem not in only:
            continue
        with open(f, encoding="utf-8", newline="") as fh:
            data = list(csv.reader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))
        rows += [dict(zip(data[0], r)) for r in data[2:]]
    return rows


def by_key(rows, *cols):
    return {tuple(r[c] for c in cols): r for r in rows}


def num(v):
    return float(v)


def close(a, b, integer):
    if integer:
        return int(round(float(a))) == int(round(float(b)))
    return abs(float(a) - float(b)) <= 1e-3 + 1e-4 * abs(float(b))


def compare(table, keycols, expected, intcols=()):
    """expected: {key: {col: value}} for every row that must be overridden."""
    mod = by_key(read(DB / table, F3_FILES), *keycols)
    van = by_key(read(V / table), *keycols)
    for k, cols in expected.items():
        if k not in mod:
            errors.append(f"{table}: no override for {k}")
            continue
        for c, v in cols.items():
            if not close(mod[k][c], v, c in intcols):
                errors.append(f"{table} {k}: {c}={mod[k][c]}, expected {v}")
        for c, v in van[k].items():  # untouched columns stay vanilla
            if c not in cols and mod[k][c] != v:
                try:
                    if close(mod[k][c], v, False):
                        continue
                except ValueError:
                    pass
                errors.append(f"{table} {k}: column {c} changed ({v} -> {mod[k][c]}) but no rule changes it")
    for k in mod:
        if k not in expected:
            errors.append(f"{table}: unexpected override row {k}")


def scaled(v, mult, integer=False):
    x = num(v) * mult
    return int(round(x)) if integer else x


# ---------------------------------------------------------------- Module 1
profile = cfg["scale"]["profiles"][cfg["scale"]["profile"]]
units = by_key(read(V / "land_units_tables"), "key")
exp = {}
for r in read(V / "land_units_templates_tables"):
    u = units.get((r["land_unit"],))
    if u is None or r["scale_num_composed_entities"] != "true" or int(r["num_composed_entities"]) <= 1:
        continue
    if u["category"] in ("inf_melee", "inf_ranged"):
        m = profile["infantry"]
    elif u["category"] == "cavalry" and u["class"] != "com":
        m = profile["cavalry"]
    else:
        m = profile["other"]
    if m == 1:
        continue
    n_old = int(r["num_composed_entities"])
    n_new = int(round(n_old * m))
    exp[(r["land_unit"], r["composed_entity"])] = {
        "num_composed_entities": n_new,
        "hp_pool": int(round(int(r["hp_pool"]) * n_new / n_old)),
    }
compare("land_units_templates_tables", ("land_unit", "composed_entity"), exp,
        intcols=("num_composed_entities", "hp_pool"))
if exp:
    # Units are split over several template rows (troops, standard bearer, officer):
    # the standard 160-man vanilla infantry unit must total 160 x profile (+-1 per row rounding).
    totals, vanilla_totals = {}, {}
    for (lu, ce), v in exp.items():
        totals[lu] = totals.get(lu, 0) + v["num_composed_entities"]
    for r in read(V / "land_units_templates_tables"):
        if (r["land_unit"], r["composed_entity"]) in exp:
            vanilla_totals[r["land_unit"]] = vanilla_totals.get(r["land_unit"], 0) + int(r["num_composed_entities"])
    std = [lu for lu, n in vanilla_totals.items()
           if n == 160 and units[(lu,)]["category"] in ("inf_melee", "inf_ranged")]
    target = 160 * profile["infantry"]
    bad = [lu for lu in std if abs(totals[lu] - target) > 2]
    if not std:
        errors.append("no standard 160-man infantry unit found to verify the scale")
    elif bad:
        errors.append(f"{len(bad)} standard infantry units do not total {target} men, e.g. {bad[0]}: {totals[bad[0]]}")

sm = cfg["scale"]["spacing_mult"]
exp = {}
for r in read(V / "unit_spacings_tables"):
    cols = {c: scaled(v, sm) for c, v in r.items()
            if c.endswith("_horizontal") or c.endswith("_vertical")}
    exp[(r["key"],)] = cols
compare("unit_spacings_tables", ("key",), exp)

cv = by_key(read(V / "campaign_variables_tables"), "variable_key")
exp_cv = {("reinforcement_radius",): {
    "value": scaled(cv[("reinforcement_radius",)]["value"], cfg["scale"]["reinforcement_radius_mult"])}}

# ---------------------------------------------------------------- Module 3
L = cfg["lethality"]
exp = {}
for r in read(V / "melee_weapons_tables"):
    exp[(r["key"],)] = {"damage": scaled(r["damage"], L["melee_damage_mult"], True),
                        "ap_damage": scaled(r["ap_damage"], L["melee_ap_mult"], True)}
compare("melee_weapons_tables", ("key",), exp, intcols=("damage", "ap_damage"))

exp = {}
for r in read(V / "land_units_tables"):
    cols = {"melee_defence": scaled(r["melee_defence"], L["melee_defence_mult"], True)}
    if r["category"] == "cavalry":
        cols["charge_bonus"] = scaled(r["charge_bonus"], L["charge_bonus_mult"], True)
    exp[(r["key"],)] = cols
compare("land_units_tables", ("key",), exp, intcols=("melee_defence", "charge_bonus"))

exp = {}
for r in read(V / "unit_shield_types_tables"):
    exp[(r["key"],)] = {"missile_block_chance": scaled(r["missile_block_chance"], L["shield_mult"], True),
                        "shield_defence_value": scaled(r["shield_defence_value"], L["shield_mult"], True)}
compare("unit_shield_types_tables", ("key",), exp,
        intcols=("missile_block_chance", "shield_defence_value"))

exp = {}
for r in read(V / "projectiles_tables"):
    if r["category"] in ("arrow", "artillery", "javelin", "sling", "axe"):
        exp[(r["key"],)] = {"muzzle_velocity": scaled(r["muzzle_velocity"], L["missile_velocity_mult"]),
                            "damage": scaled(r["damage"], L["missile_damage_mult"], True),
                            "ap_damage": scaled(r["ap_damage"], L["missile_ap_mult"], True)}
compare("projectiles_tables", ("key",), exp, intcols=("damage", "ap_damage"))

exp = {}
for r in read(V / "_kv_morale_tables"):
    if r["key"].startswith(("recent_casualties_penalty", "extended_casualties_penalty")):
        exp[(r["key"],)] = {"value": scaled(r["value"], L["casualty_morale_mult"])}
compare("_kv_morale_tables", ("key",), exp)

mount_entities = {r["entity"] for r in read(V / "mounts_tables") if r["entity"]}
exp = {}
for r in read(V / "battle_entities_tables"):
    if r["key"] in mount_entities:
        exp[(r["key"],)] = {"mass": scaled(r["mass"], L["cavalry_mass_mult"]),
                            "charge_speed": scaled(r["charge_speed"], L["charge_speed_mult"])}
if not exp:
    errors.append("no mount battle entities found")
compare("battle_entities_tables", ("key",), exp)

# ---------------------------------------------------------------- Module 6
Fz = cfg["fatigue"]
exp = {}
for r in read(V / "_kv_fatigue_tables"):
    if r["key"] in ("charging", "combat", "running", "shooting",
                    "combat_historical_mode", "running_historical_mode"):
        exp[(r["key"],)] = {"value": scaled(r["value"], Fz["accumulation_mult"])}
compare("_kv_fatigue_tables", ("key",), exp)

mod_fe = by_key(read(DB / "unit_fatigue_effects_tables", F3_FILES), "fatigue_level", "stat")
want = {("threshold_tired", "scalar_speed"): Fz["tired_speed"],
        ("threshold_very_tired", "scalar_speed"): Fz["very_tired_speed"],
        ("threshold_exhausted", "scalar_speed"): Fz["exhausted_speed"],
        ("threshold_tired", "stat_melee_defence"): Fz["tired_defence"],
        ("threshold_very_tired", "stat_melee_defence"): Fz["very_tired_defence"],
        ("threshold_exhausted", "stat_melee_defence"): Fz["exhausted_defence"]}
for k, v in want.items():
    if k not in mod_fe or not close(mod_fe[k]["value"], v, False):
        errors.append(f"unit_fatigue_effects {k}: expected {v}, got {mod_fe.get(k, {}).get('value')}")
for k in mod_fe:
    if k not in want:
        errors.append(f"unit_fatigue_effects: unexpected override {k}")
# Penalties must get steeper with fatigue: speed and melee defence never rise as a unit
# tires (a missing row means x1.0), and strictly fall from Tired to Very Tired to Exhausted.
order = ["threshold_fresh", "threshold_active", "threshold_winded", "threshold_tired",
         "threshold_very_tired", "threshold_exhausted"]
for stat in ("scalar_speed", "stat_melee_defence"):
    eff = {l: 1.0 for l in order}
    for r in read(V / "unit_fatigue_effects_tables"):
        if r["stat"] == stat and r["fatigue_level"] in eff:
            eff[r["fatigue_level"]] = num(r["value"])
    for k, r in mod_fe.items():
        if k[1] == stat:
            eff[k[0]] = num(r["value"])
    seq = [eff[l] for l in order]
    if seq != sorted(seq, reverse=True):
        errors.append(f"fatigue {stat} not monotonic over {order}: {seq}")
    tail = seq[3:]
    if not (tail[0] > tail[1] > tail[2]):
        errors.append(f"fatigue {stat}: Tired > Very Tired > Exhausted expected, got {tail}")

# ---------------------------------------------------------------- campaign_variables
mod_cv_all = by_key(read(DB / "campaign_variables_tables"), "variable_key")
mod_cv = by_key(read(DB / "campaign_variables_tables", F3_FILES), "variable_key")
for k, cols in exp_cv.items():
    if k not in mod_cv or not close(mod_cv[k]["value"], cols["value"], False):
        errors.append(f"campaign_variables {k}: expected {cols['value']}")

# ---------------------------------------------------------------- army structure untouched
protected = ["military_force_types_tables", "retinues_tables", "retinue_templates_tables",
             "retinue_template_slots_tables", "retinue_slot_types_tables", "retinue_types_tables",
             "retinue_slot_initial_units_tables"]
for t in protected:
    if (DB / t).exists():
        errors.append(f"{t} overridden: the 3 generals x 6 units structure must stay vanilla")
if ("base_force_retinues_deployable_per_turn",) in mod_cv_all:
    errors.append("campaign_variables base_force_retinues_deployable_per_turn overridden")

if errors:
    print("FAIL")
    for e in errors[:40]:
        print(" -", e)
    if len(errors) > 40:
        print(f" ... and {len(errors) - 40} more")
    sys.exit(1)
print(f"OK: battle DB overrides match vanilla x config (profile {cfg['scale']['profile']}); "
      "army structure untouched")
