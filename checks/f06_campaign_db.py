"""F6 check: campaign DB (Module 7 DB layer, Module 9, AI-1), recomputed from vanilla x config.

Supplies (= military force morale, docs/schema-notes.md):
  campaign_variables military_force_morale_max / _starting_value / _low_level = supply.*
  (start <= max, max in the spec's 45-50 range).
Hostile drain: every junction row of 3k_main_effect_force_military_supplies_territory_hostile_or_not_own
  with a negative value x supply.hostile_drain_mult (only written when the mult is not 1).
Zero supplies: attrition_morale / attrition_morale_very_low damage x supply.zero_attrition_mult;
  in 3k_main_effect_bundle_military_supply_empty the vanilla morale penalty is x
  supply.zero_morale_mult (same scope, must be harsher) and a starting-fatigue row is added.
Junction rows are keyed by the table's real primary key (effect_bundle_key, effect_key),
  so an override with a different scope is still recognised as replacing the vanilla row.
Winter (Module 9): both winter bundles' supply drain x seasons.winter_drain_mult, plus a
  campaign movement penalty of (seasons.winter_movement_mult - 1) x 100 %.
AI-1: no supply/attrition/season CAI variables exist (recorded decision): cai_variables untouched.
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "checks"))
from abilities_common import DB, V, read  # noqa: E402
from gen_db import load_config  # noqa: E402

cfg = load_config()
S, SE = cfg["supply"], cfg["seasons"]
errors = []
J = "effect_bundles_to_effects_junctions_tables"
HOSTILE = "3k_main_effect_force_military_supplies_territory_hostile_or_not_own"
WINTER_FX = "3k_main_effect_force_military_supplies_from_winter"
MOVE_FX = "3k_main_effect_force_all_campaign_movement_range"
WINTERS = ("3k_main_effect_bundle_campaign_ground_type_winter", "3k_main_effect_bundle_campaign_ground_type_winter_mild")
EMPTY = "3k_main_effect_bundle_military_supply_empty"


def close(a, b):
    return abs(float(a) - float(b)) <= 1e-3

# supplies
cv = {r["variable_key"]: float(r["value"]) for r in read(DB / "campaign_variables_tables")}
for k, v in {"military_force_morale_max": S["max"], "military_force_morale_starting_value": S["start"],
             "military_force_morale_low_level": S["low_level"]}.items():
    if k not in cv or not close(cv[k], v):
        errors.append(f"campaign_variables {k}: expected {v}, got {cv.get(k)}")
if not 45 <= S["max"] <= 50:
    errors.append("supply.max must be within the spec's 45-50")
if S["start"] > S["max"] or S["low_level"] >= S["start"]:
    errors.append("supply values must satisfy low_level < start <= max")

vj = read(V / J)
# real primary key of the junction table: (effect_bundle_key, effect_key)
mj = {(r["effect_bundle_key"], r["effect_key"]): r for r in read(DB / J)}
vjk = {(r["effect_bundle_key"], r["effect_key"]): r for r in vj}
for k, r in mj.items():  # an override must keep the vanilla scope (only scale values)
    if k in vjk and r["effect_scope"] != vjk[k]["effect_scope"]:
        errors.append(f"{k}: override changes scope {vjk[k]['effect_scope']} -> {r['effect_scope']}")

# hostile drain
hostile = [r for r in vj if r["effect_key"] == HOSTILE and float(r["value"]) < 0]
if not hostile:
    errors.append("no vanilla hostile drain rows found")
for r in hostile:
    k = (r["effect_bundle_key"], r["effect_key"])
    if S["hostile_drain_mult"] == 1:
        if k in mj:
            errors.append(f"hostile drain {k[0]} overridden although hostile_drain_mult is 1")
    elif k not in mj or not close(mj[k]["value"], float(r["value"]) * S["hostile_drain_mult"]):
        errors.append(f"hostile drain {k[0]}: expected {float(r['value']) * S['hostile_drain_mult']}")
for k, r in mj.items():
    if k[1] == HOSTILE and float(vjk.get(k, {"value": "-1"})["value"]) >= 0:
        errors.append(f"positive (bandit) hostile-territory row {k[0]} must stay vanilla")

# winter
for b in WINTERS:
    vr = [r for r in vj if r["effect_bundle_key"] == b and r["effect_key"] == WINTER_FX]
    if len(vr) != 1:
        errors.append(f"{b}: expected one vanilla winter supply row")
        continue
    vr = vr[0]
    k = (b, WINTER_FX)
    if k not in mj or not close(mj[k]["value"], float(vr["value"]) * SE["winter_drain_mult"]):
        errors.append(f"{b}: winter drain should be {float(vr['value']) * SE['winter_drain_mult']}")
    mk = (b, MOVE_FX)
    want = (SE["winter_movement_mult"] - 1) * 100
    if mk not in mj or not close(mj[mk]["value"], want):
        errors.append(f"{b}: movement penalty {want}% missing")
    elif mj[mk]["effect_scope"] != vr["effect_scope"]:
        errors.append(f"{b}: movement penalty must use the winter bundle's scope")
    elif mj[mk]["advancement_stage"] != vr["advancement_stage"]:
        errors.append(f"{b}: movement penalty must apply at the same stage as the winter drain")

# zero supplies
dmg = {r["key"]: float(r["percent_unit_damage"]) for r in read(DB / "campaign_map_attrition_damages_tables")}
vdmg = {r["key"]: float(r["percent_unit_damage"]) for r in read(V / "campaign_map_attrition_damages_tables")}
for k in ("attrition_morale", "attrition_morale_very_low"):
    if k not in dmg or not close(dmg[k], vdmg[k] * S["zero_attrition_mult"]):
        errors.append(f"attrition {k}: expected {vdmg[k] * S['zero_attrition_mult']}")
for k in dmg:
    if k not in ("attrition_morale", "attrition_morale_very_low"):
        errors.append(f"attrition {k} changed without a rule")
MORALE = (EMPTY, "3k_main_effect_unit_stats_morale_abs")
LEVEL = S["zero_begin_fatigue_level"]
vanilla_levels = {int(r["effect"].rsplit("_", 1)[1]) for r in read(V / "effects_tables")
                  if r["effect"].startswith("3k_main_effect_force_begin_fatigue_")}
if LEVEL not in vanilla_levels:
    errors.append(f"supply.zero_begin_fatigue_level {LEVEL} has no vanilla effect (levels {sorted(vanilla_levels)})")
FATIGUE = (EMPTY, f"3k_main_effect_force_begin_fatigue_{LEVEL}")
for k in mj:  # exactly one begin-fatigue row, the one for the configured level
    if k[0] == EMPTY and k[1].startswith("3k_main_effect_force_begin_fatigue_") and k != FATIGUE:
        errors.append(f"{EMPTY}: {k[1]} does not match the configured level {LEVEL}")
want = {MORALE: float(vjk[MORALE]["value"]) * S["zero_morale_mult"],
        FATIGUE: S["zero_begin_fatigue_level"]}
for k, v in want.items():
    if k not in mj or not close(mj[k]["value"], v):
        errors.append(f"{EMPTY}: {k[1]} = {v} missing")
if MORALE in mj and not float(mj[MORALE]["value"]) < float(vjk[MORALE]["value"]):
    errors.append(f"0-supply morale {mj[MORALE]['value']} must be harsher than vanilla {vjk[MORALE]['value']}")
if FATIGUE in mj and mj[FATIGUE]["effect_scope"] != "army_to_army_own":
    errors.append("begin_fatigue must use army_to_army_own (its vanilla scope)")

# every override row in the junction table must come from a rule above
allowed = {k for k in mj if (k[1] == HOSTILE) or (k[0] in WINTERS) or k in want}
for k in mj:
    if k not in allowed and not k[0].startswith("apoc3k_"):
        errors.append(f"unexpected effect junction override {k}")

if (DB / "cai_variables_tables").exists():
    errors.append("cai_variables overridden: no supply/attrition levers exist (decision); keep vanilla")

if errors:
    print("FAIL")
    for e in errors[:40]:
        print(" -", e)
    sys.exit(1)
print("OK: campaign supply, winter and attrition DB changes match config")
