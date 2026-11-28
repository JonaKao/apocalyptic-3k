"""F4 check: fire DB tuning (Module 2) and the hidden fire abilities, recomputed from
vanilla x config/config.lua.

_kv_fire_values: chances x spread_mult (max 1), propagation intervals / spread_mult,
  propagation distance and intensity x spread_mult; catch-fire chance x ignition_mult
  (max 1), ignition damping and smoking threshold / ignition_mult; building fire damage x
  burn_damage_mult.
_kv_rules: fire_damage_only_applies_to_siege_equipment = 0 when fire.fire_damages_troops.
ground_types: grass burn_rate / minimum_threshold, scrub and wooden_floor minimum_threshold.
Ground fire: the engine's burning-ground phase 3k_main_vegetation_fire_spread gets its
  stat_morale x ground_morale_mult and its (additive) fatigue_change_ratio x fatigue_mult.
Abilities: apoc3k_ability_fire_containment (fire resistance + morale that cancels the shock;
  switched off by the engine on melee or rout, not usable in melee) and
  apoc3k_ability_fire_shock (the same morale/fatigue as burning ground), both hidden,
  self-target, side-effect free, on every land unit.
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "checks"))
from abilities_common import DB, V, check_hidden_ability, read  # noqa: E402
from gen_db import load_config  # noqa: E402

cfg = load_config()
F = cfg["fire"]
errors = []


def kv(folder):
    return {r["key"]: float(r["value"]) for r in read(folder)}


van = kv(V / "_kv_fire_values_tables")
mod = kv(DB / "_kv_fire_values_tables")
sp, ig = F["spread_mult"], F["ignition_mult"]
expect = {
    "vegetation_propagation_chance": min(1.0, van["vegetation_propagation_chance"] * sp),
    "vegetation_propagate_chance_from_smoke_to_fire": min(1.0, van["vegetation_propagate_chance_from_smoke_to_fire"] * sp),
    "vegetation_propagation_frequency": van["vegetation_propagation_frequency"] / sp,
    "flammable_object_propagation_frequency": van["flammable_object_propagation_frequency"] / sp,
    "fire_propagation_distance": van["fire_propagation_distance"] * sp,
    "fire_intensity_increase": van["fire_intensity_increase"] * sp,
    "vegetation_catch_fire_chance": min(1.0, van["vegetation_catch_fire_chance"] * ig),
    "ground_ignition_damp_modifier": van["ground_ignition_damp_modifier"] / ig,
    "building_ignition_damp_modifier": van["building_ignition_damp_modifier"] / ig,
    "smoking_ignition_threshold_percentage": van["smoking_ignition_threshold_percentage"] / ig,
    "fire_damage_building_modifier": van["fire_damage_building_modifier"] * F["burn_damage_mult"],
}
for k, v in expect.items():
    if k not in mod:
        errors.append(f"_kv_fire_values: {k} not overridden")
    elif abs(mod[k] - v) > 1e-3:
        errors.append(f"_kv_fire_values: {k}={mod[k]}, expected {v}")
for k in mod:
    if k not in expect:
        errors.append(f"_kv_fire_values: unexpected override {k}")
if sp > 1 and not mod.get("vegetation_propagation_frequency", 1e9) < van["vegetation_propagation_frequency"]:
    errors.append("fire must spread more often than vanilla")

rules = kv(DB / "_kv_rules_tables")
if F["fire_damages_troops"]:
    if rules.get("fire_damage_only_applies_to_siege_equipment") != 0.0:
        errors.append("_kv_rules fire_damage_only_applies_to_siege_equipment must be 0 (fire hurts troops)")
elif "fire_damage_only_applies_to_siege_equipment" in rules:
    errors.append("fire_damage_only_applies_to_siege_equipment overridden though fire_damages_troops is false")

ground = {r["type"]: r for r in read(DB / "ground_types_tables")}
want = {("grass", "burn_rate"): F["grass_burn_rate"], ("grass", "minimum_threshold"): F["grass_min_threshold"],
        ("scrub", "minimum_threshold"): F["scrub_min_threshold"],
        ("wooden_floor", "minimum_threshold"): F["wood_min_threshold"]}
vground = {r["type"]: r for r in read(V / "ground_types_tables")}
for (t, c), v in want.items():
    if t not in ground or abs(float(ground[t][c]) - v) > 1e-3:
        errors.append(f"ground_types {t}.{c}: expected {v}")
for t, r in ground.items():
    for c, v in r.items():
        if (t, c) not in want and c != "type" and v != vground[t][c]:
            errors.append(f"ground_types {t}.{c} changed without a rule")
if ground.get("scrub") and float(ground["scrub"]["minimum_threshold"]) >= float(vground["scrub"]["minimum_threshold"]):
    errors.append("scrub must ignite more easily than vanilla")

vph = {r["id"]: r for r in read(V / "special_ability_phases_tables")}["3k_main_vegetation_fire_spread"]
vmor = [r for r in read(V / "special_ability_phase_stat_effects_tables")
        if r["phase"] == "3k_main_vegetation_fire_spread" and r["stat"] == "stat_morale"][0]
fire_ratio = float(vph["fatigue_change_ratio"]) * F["fatigue_mult"]
fire_morale = float(vmor["value"]) * F["ground_morale_mult"]
mph = {r["id"]: r for r in read(DB / "special_ability_phases_tables")}.get("3k_main_vegetation_fire_spread")
if mph is None:
    errors.append("vanilla burning-ground phase not overridden")
else:
    if abs(float(mph["fatigue_change_ratio"]) - fire_ratio) > 1e-4:
        errors.append(f"ground fire fatigue ratio {mph['fatigue_change_ratio']}, expected {fire_ratio}")
    for c, v in vph.items():
        if c not in ("fatigue_change_ratio",) and mph[c] != v:
            errors.append(f"ground fire phase column {c} changed without a rule")
mmor = [r for r in read(DB / "special_ability_phase_stat_effects_tables")
        if r["phase"] == "3k_main_vegetation_fire_spread"]
if len(mmor) != 1 or abs(float(mmor[0]["value"]) - fire_morale) > 1e-3:
    errors.append(f"ground fire morale must be {fire_morale}")
if F["ground_morale_mult"] > 1 and not fire_morale < float(vmor["value"]):
    errors.append("ground fire morale shock must be harsher than vanilla")
if F["containment_morale_bonus"] < -fire_morale:
    errors.append("containment morale bonus must cancel the fire shock")

B = cfg["battle"]
errors += check_hidden_ability(
    "apoc3k_ability_fire_containment", B["effect_duration_s"],
    {("stat_resistance_flame", "add"): F["containment_fire_resist"],
     ("stat_morale", "add"): F["containment_morale_bonus"]},
    auto_deactivate=("engaged_in_melee", "unit_is_routing"),
    invalid_usage=("engaged_in_melee",), recharge_s=B["ability_recharge_s"])
errors += check_hidden_ability(
    "apoc3k_ability_fire_shock", B["effect_duration_s"],
    {("stat_morale", "add"): fire_morale},
    fatigue_ratio=fire_ratio, recharge_s=B["ability_recharge_s"])

if errors:
    print("FAIL")
    for e in errors[:40]:
        print(" -", e)
    sys.exit(1)
print("OK: fire DB tuning and hidden fire abilities match config")
