"""F7 check: the "supply line severed" force effect bundles (Module 7 payload, AI-2).

apoc3k_bundle_supply_line_severed_human / _ai: force bundles with a visible title and
description, each with
  3k_dlc07_effect_force_military_supplies_from_faction_council (force_to_force_own) =
      interdiction.drain_human / drain_ai  (the effect CA's own council events use to drain
      a force's supplies anywhere)
  3k_main_effect_force_all_campaign_movement_range (force_to_force_own) =
      (interdiction.movement_mult - 1) x 100 %
The AI drain must be softer than the human one (AI-2 reaction buffer).
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "checks"))
from abilities_common import DB, V, read  # noqa: E402
from gen_db import load_config  # noqa: E402

I = load_config()["interdiction"]
errors = []
SUPPLY = "3k_dlc07_effect_force_military_supplies_from_faction_council"
MOVE = "3k_main_effect_force_all_campaign_movement_range"
bundles = {r["key"]: r for r in read(DB / "effect_bundles_tables")}
vanilla_icons = {r["ui_icon"] for r in read(V / "effect_bundles_tables")}
junction = {(r["effect_bundle_key"], r["effect_key"]): r for r in read(DB / "effect_bundles_to_effects_junctions_tables")}

for who, drain in (("human", I["drain_human"]), ("ai", I["drain_ai"])):
    key = f"apoc3k_bundle_supply_line_severed_{who}"
    b = bundles.get(key)
    if b is None:
        errors.append(f"{key} missing from effect_bundles_tables")
        continue
    if b["bundle_target"] != "force":
        errors.append(f"{key}: bundle_target must be force")
    if not b["localised_title"].strip() or not b["localised_description"].strip():
        errors.append(f"{key}: needs a title and description for the player")
    if b["ui_icon"] not in vanilla_icons:
        errors.append(f"{key}: icon {b['ui_icon']} is not a vanilla icon (no custom UI)")
    for eff, want in ((SUPPLY, drain), (MOVE, (I["movement_mult"] - 1) * 100)):
        r = junction.get((key, eff))
        if r is None:
            errors.append(f"{key}: no {eff} row")
        else:
            if abs(float(r["value"]) - want) > 1e-3:
                errors.append(f"{key}: {eff} = {r['value']}, expected {want}")
            if r["effect_scope"] != "force_to_force_own":
                errors.append(f"{key}: {eff} scope must be force_to_force_own")
    extra = [k for k in junction if k[0] == key and k[1] not in (SUPPLY, MOVE)]
    if extra:
        errors.append(f"{key}: unexpected effects {extra}")
if not I["drain_ai"] > I["drain_human"]:
    errors.append("AI drain must be softer than human drain (AI-2)")
if not (I["drain_human"] == -30 and I["drain_ai"] == -18):
    print("note: drains differ from the spec's -30 / -18 (config change)")

if errors:
    print("FAIL")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("OK: supply-line-severed bundles match config")
