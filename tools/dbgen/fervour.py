"""Module 10: Yellow Turban fervour tier bundles (force bundles, one per configured tier).

Each cancels tier.offset x fervour.drain_base of the hostile-territory supply drain with the
vanilla hostile-drain effect (it only acts in hostile land, like vanilla's foreign-land
bundles); a tier with `forage` also adds supplies with CA's council supply effect.
checks/f09_fervour_db.py recomputes these rows.
"""
from gen_db import generator

HOSTILE = "3k_main_effect_force_military_supplies_territory_hostile_or_not_own"
FORAGE = "3k_dlc07_effect_force_military_supplies_from_faction_council"


@generator
def fervour_tiers(ctx):
    eb = ctx.vanilla("effect_bundles_tables")
    template = next(r for r in eb.rows if r["key"] == "3k_main_effect_bundle_military_supply_empty")
    jt = ctx.vanilla("effect_bundles_to_effects_junctions_tables")
    base = ctx.cfg_get("fervour.drain_base")
    bundles, effects = [], []
    for i, t in enumerate(ctx.cfg_get("fervour.tiers"), 1):
        key = f"apoc3k_bundle_fervour_tier_{i}"
        pct = int(round(t["offset"] * 100))
        desc = (f"The people here believe. Sympathisers feed this army, offsetting {pct}% of the "
                "supply drain in hostile land.")
        if t.get("forage"):
            desc += " Villagers even bring extra stores."
        bundles.append(dict(template, key=key, localised_title=f"Fervour of the Faithful ({i})",
                            localised_description=desc, ui_icon="military_supplies.png",
                            bundle_target="force", icon_supplement_colour_type="positive",
                            show_in_generic_bundle_display="true"))
        effects.append({"effect_bundle_key": key, "effect_key": HOSTILE, "effect_scope": "force_to_force_own",
                        "value": t["offset"] * base, "advancement_stage": "start_turn_completed"})
        if t.get("forage"):
            effects.append({"effect_bundle_key": key, "effect_key": FORAGE, "effect_scope": "force_to_force_own",
                            "value": t["forage"], "advancement_stage": "start_turn_completed"})
    return [eb.new("apoc3k_fervour", bundles), jt.new("apoc3k_fervour", effects)]
