"""F5 check: rout and command DB changes (Modules 4, 5), recomputed from vanilla x config.

_kv_morale: units shatter after rout.rally_shatter_after_routs routs, or after the first /
  second rout if casualties exceed rout.shatter_first / second_rout_casualties (all lower
  than vanilla, so broken units stay broken).
_kv_rules: pursuit_charge_bonus_modifier x rout.pursuit_charge_bonus_mult.
Abilities: apoc3k_ability_rout_slaughter (melee defence x rout.melee_defence_mult, armour x
  rout.armour_mult, speed x rout.speed_mult, shield block x rout.missile_block_mult; lasts
  battle.effect_duration_s and is re-applied while pursued) and
  apoc3k_ability_command_collapse (melee defence and bracing x0.5, morale add
  decapitation.morale_penalty; lasts decapitation.duration_s).
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "checks"))
from abilities_common import DB, V, check_hidden_ability, read  # noqa: E402
from gen_db import load_config  # noqa: E402

cfg = load_config()
R, D, B = cfg["rout"], cfg["decapitation"], cfg["battle"]
errors = []


def kv(folder):
    return {r["key"]: float(r["value"]) for r in read(folder)}


vm, mm = kv(V / "_kv_morale_tables"), kv(DB / "_kv_morale_tables")
want = {"shatter_after_rout_count": R["rally_shatter_after_routs"],
        "shatter_after_first_rout_if_casulties_higher_than": R["shatter_first_rout_casualties"],
        "shatter_after_second_rout_if_casulties_higher_than": R["shatter_second_rout_casualties"]}
for k, v in want.items():
    if k not in mm or abs(mm[k] - v) > 1e-4:
        errors.append(f"_kv_morale {k}: expected {v}, got {mm.get(k)}")
    elif not mm[k] < vm[k]:
        errors.append(f"_kv_morale {k}: must be lower than vanilla {vm[k]} (units shatter sooner)")

vr, mr = kv(V / "_kv_rules_tables"), kv(DB / "_kv_rules_tables")
exp = vr["pursuit_charge_bonus_modifier"] * R["pursuit_charge_bonus_mult"]
if abs(mr.get("pursuit_charge_bonus_modifier", -1) - exp) > 1e-3:
    errors.append(f"_kv_rules pursuit_charge_bonus_modifier: expected {exp}")

if not (0.5 <= 1 - R["armour_mult"] <= 0.75):
    errors.append("rout.armour_mult must cut armour by 50-75% (spec Module 4)")
if not (0.85 <= R["speed_mult"] <= 0.9):
    errors.append("rout.speed_mult must be a 10-15% flee-speed penalty (spec Module 4)")

errors += check_hidden_ability(
    "apoc3k_ability_rout_slaughter", B["effect_duration_s"],
    {("stat_melee_defence", "mult"): R["melee_defence_mult"], ("stat_armour", "mult"): R["armour_mult"],
     ("scalar_speed", "mult"): R["speed_mult"], ("stat_missile_block_chance", "mult"): R["missile_block_mult"]},
    recharge_s=B["ability_recharge_s"])
errors += check_hidden_ability(
    "apoc3k_ability_command_collapse", D["duration_s"],
    {("stat_melee_defence", "mult"): D["melee_defence_mult"],
     ("scalar_bracing", "mult"): D["charge_resist_mult"],
     ("stat_morale", "add"): D["morale_penalty"]},
    recharge_s=B["ability_recharge_s"])

if errors:
    print("FAIL")
    for e in errors[:40]:
        print(" -", e)
    sys.exit(1)
print("OK: rout and command-collapse DB changes match config")
