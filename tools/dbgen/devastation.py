"""Module 8: the Devastated Land region bundle. The campaign script applies it with a turn
count (cm:modify_region(key):apply_effect_bundle(key, turns)), so the engine counts it down
and keeps it in saves. checks/f08_devastation_db.py recomputes these rows.
"""
from gen_db import generator

KEY = "apoc3k_bundle_devastated_land"


@generator
def devastated_land(ctx):
    eb = ctx.vanilla("effect_bundles_tables")
    template = next(r for r in eb.rows if r["key"] == "3k_main_effect_bundle_military_supply_empty")
    bundle = dict(template, key=KEY, localised_title="Devastated Land",
                  localised_description="War has stripped this land bare. Fields are burnt, granaries "
                  "looted and villages empty: armies here find nothing to eat and few recruits.",
                  ui_icon="military_supplies.png", bundle_target="region",
                  icon_supplement_colour_type="negative", show_in_generic_bundle_display="true")
    pct = lambda m: (ctx.cfg_get(m) - 1) * 100  # noqa: E731
    effects = [
        ("3k_main_effect_force_military_supplies_from_faction_support", "region_to_force_any",
         ctx.cfg_get("devastation.supply_drain")),
        ("3k_main_effect_replenishment_faction", "region_to_force_any", pct("devastation.replenishment_mult")),
        ("3k_main_effect_province_food_mod", "region_to_province_own", pct("devastation.food_mult")),
        ("3k_main_effect_economy_gdp_mod_all", "region_to_region_own", pct("devastation.income_mult")),
    ]
    jt = ctx.vanilla("effect_bundles_to_effects_junctions_tables")
    rows = [{"effect_bundle_key": KEY, "effect_key": e, "effect_scope": s, "value": v,
             "advancement_stage": "start_turn_completed"} for e, s, v in effects]
    return [eb.new("apoc3k_devastation", [bundle]), jt.new("apoc3k_devastation", rows)]
