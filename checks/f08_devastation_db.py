"""F8 check: the Devastated Land region effect bundle (Module 8).

apoc3k_bundle_devastated_land: region bundle with a title/description and a vanilla icon,
effects (values from config/config.lua, scopes with a vanilla precedent or the matching
"any force" scope):
  3k_main_effect_force_military_supplies_from_faction_support  region_to_force_any   = devastation.supply_drain
  3k_main_effect_replenishment_faction                         region_to_force_any   = (replenishment_mult - 1) x 100
  3k_main_effect_province_food_mod                             region_to_province_own = (food_mult - 1) x 100
  3k_main_effect_economy_gdp_mod_all                           region_to_region_own  = (income_mult - 1) x 100
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "checks"))
from abilities_common import DB, V, read  # noqa: E402
from gen_db import load_config  # noqa: E402

D = load_config()["devastation"]
KEY = "apoc3k_bundle_devastated_land"
errors = []
want = {
    "3k_main_effect_force_military_supplies_from_faction_support": ("region_to_force_any", D["supply_drain"]),
    "3k_main_effect_replenishment_faction": ("region_to_force_any", (D["replenishment_mult"] - 1) * 100),
    "3k_main_effect_province_food_mod": ("region_to_province_own", (D["food_mult"] - 1) * 100),
    "3k_main_effect_economy_gdp_mod_all": ("region_to_region_own", (D["income_mult"] - 1) * 100),
}
b = {r["key"]: r for r in read(DB / "effect_bundles_tables")}.get(KEY)
if b is None:
    errors.append(f"{KEY} missing")
else:
    if b["bundle_target"] != "region":
        errors.append("bundle_target must be region")
    if not b["localised_title"].strip() or not b["localised_description"].strip():
        errors.append("needs a title and description")
    if b["ui_icon"] not in {r["ui_icon"] for r in read(V / "effect_bundles_tables")}:
        errors.append(f"icon {b['ui_icon']} is not a vanilla icon")
rows = {r["effect_key"]: r for r in read(DB / "effect_bundles_to_effects_junctions_tables")
        if r["effect_bundle_key"] == KEY}
if set(rows) != set(want):
    errors.append(f"effects {sorted(rows)}, expected {sorted(want)}")
for eff, (scope, value) in want.items():
    r = rows.get(eff)
    if r and (r["effect_scope"] != scope or abs(float(r["value"]) - value) > 1e-3):
        errors.append(f"{eff}: {r['effect_scope']} {r['value']}, expected {scope} {value}")
if not (D["duration_min"] == 4 and D["duration_max"] == 6):
    print("note: devastation duration differs from the spec's 4-6 turns (config change)")
if not D["duration_min"] <= D["duration_max"] or D["casualty_threshold"] >= D["big_battle_casualties"]:
    errors.append("devastation durations / casualty thresholds out of order")

if errors:
    print("FAIL")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("OK: Devastated Land bundle matches config")
