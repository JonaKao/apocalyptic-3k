"""F9 check: Yellow Turban fervour tier bundles (Module 10).

apoc3k_bundle_fervour_tier_1..N (one per entry of fervour.tiers): force bundles with a title,
description and vanilla icon, each with
  3k_main_effect_force_military_supplies_territory_hostile_or_not_own (force_to_force_own)
      = + tier.offset x fervour.drain_base   (cancels that share of the hostile drain; the
        effect only acts in hostile territory, like vanilla's foreign-land bundles)
and, for a tier with `forage`, also
  3k_dlc07_effect_force_military_supplies_from_faction_council (force_to_force_own) = + forage
Tier mins ascend, offsets ascend and stay within 0..1 (spec: 25 / 50 / 80 / 100 %).
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "checks"))
from abilities_common import DB, V, read  # noqa: E402
from gen_db import load_config  # noqa: E402

F = load_config()["fervour"]
HOSTILE = "3k_main_effect_force_military_supplies_territory_hostile_or_not_own"
FORAGE = "3k_dlc07_effect_force_military_supplies_from_faction_council"
errors = []
bundles = {r["key"]: r for r in read(DB / "effect_bundles_tables")}
icons = {r["ui_icon"] for r in read(V / "effect_bundles_tables")}
junction = {}
for r in read(DB / "effect_bundles_to_effects_junctions_tables"):
    junction.setdefault(r["effect_bundle_key"], {})[r["effect_key"]] = r

tiers = F["tiers"]
mins = [t["min"] for t in tiers]
offs = [t["offset"] for t in tiers]
if mins != sorted(mins) or offs != sorted(offs) or not all(0 < o <= 1 for o in offs):
    errors.append("fervour tiers must ascend with offsets in (0, 1]")
if [(t["min"], t["offset"]) for t in tiers] != [(50, 0.25), (65, 0.5), (80, 0.8), (95, 1.0)]:
    print("note: fervour tiers differ from the spec's 50/65/80/95 -> 25/50/80/100 % (config change)")

for i, t in enumerate(tiers, 1):
    key = f"apoc3k_bundle_fervour_tier_{i}"
    b = bundles.get(key)
    if b is None:
        errors.append(f"{key} missing")
        continue
    if b["bundle_target"] != "force" or not b["localised_title"].strip() or b["ui_icon"] not in icons:
        errors.append(f"{key}: must be a force bundle with a title and a vanilla icon")
    want = {HOSTILE: t["offset"] * F["drain_base"]}
    if t.get("forage"):
        want[FORAGE] = t["forage"]
    got = junction.get(key, {})
    if set(got) != set(want):
        errors.append(f"{key}: effects {sorted(got)}, expected {sorted(want)}")
    for eff, v in want.items():
        r = got.get(eff)
        if r and (abs(float(r["value"]) - v) > 1e-3 or r["effect_scope"] != "force_to_force_own"):
            errors.append(f"{key}: {eff} {r['effect_scope']} {r['value']}, expected force_to_force_own {v}")
if f"apoc3k_bundle_fervour_tier_{len(tiers) + 1}" in bundles:
    errors.append("more tier bundles than configured tiers")

if errors:
    print("FAIL")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print(f"OK: {len(tiers)} fervour tier bundles match config")
