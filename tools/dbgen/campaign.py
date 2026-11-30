"""Campaign DB: scarce supplies (Module 7 DB layer) and brutal winters (Module 9).

Army supplies are military force morale (docs/schema-notes.md). checks/f06_campaign_db.py
recomputes everything here.
"""
from gen_db import generator

J = "effect_bundles_to_effects_junctions_tables"
HOSTILE = "3k_main_effect_force_military_supplies_territory_hostile_or_not_own"
WINTER_FX = "3k_main_effect_force_military_supplies_from_winter"
MOVE_FX = "3k_main_effect_force_all_campaign_movement_range"
WINTERS = ("3k_main_effect_bundle_campaign_ground_type_winter", "3k_main_effect_bundle_campaign_ground_type_winter_mild")
EMPTY = "3k_main_effect_bundle_military_supply_empty"


@generator
def supply_caps(ctx):
    t = ctx.vanilla("campaign_variables_tables")
    want = {"military_force_morale_max": ctx.cfg_get("supply.max"),
            "military_force_morale_starting_value": ctx.cfg_get("supply.start"),
            "military_force_morale_low_level": ctx.cfg_get("supply.low_level")}
    return t.new("apoc3k_supply", [dict(r, value=want[r["variable_key"]]) for r in t.rows
                                   if r["variable_key"] in want])


@generator
def supply_effects(ctx):
    t = ctx.vanilla(J)
    rows = []
    hm = ctx.cfg_get("supply.hostile_drain_mult")
    if hm != 1:
        rows += [dict(r, value=float(r["value"]) * hm) for r in t.rows
                 if r["effect_key"] == HOSTILE and float(r["value"]) < 0]
    wm = ctx.cfg_get("seasons.winter_drain_mult")
    move = (ctx.cfg_get("seasons.winter_movement_mult") - 1) * 100
    for r in t.rows:
        if r["effect_bundle_key"] in WINTERS and r["effect_key"] == WINTER_FX:
            rows.append(dict(r, value=float(r["value"]) * wm))
            rows.append(dict(r, effect_key=MOVE_FX, value=move))
    # The junction's primary key is (bundle, effect): scale vanilla's own row and keep its scope.
    zm = ctx.cfg_get("supply.zero_morale_mult")
    rows += [dict(r, value=float(r["value"]) * zm) for r in t.rows
             if r["effect_bundle_key"] == EMPTY and r["effect_key"] == "3k_main_effect_unit_stats_morale_abs"]
    # vanilla pairs each starting-fatigue level with its own effect (begin_fatigue_3 = 3, ...)
    level = int(ctx.cfg_get("supply.zero_begin_fatigue_level"))
    rows.append({"effect_bundle_key": EMPTY, "effect_key": f"3k_main_effect_force_begin_fatigue_{level}",
                 "effect_scope": "army_to_army_own", "value": level,
                 "advancement_stage": "start_turn_completed"})
    return t.new("apoc3k_supply", rows)


@generator
def supply_attrition(ctx):
    t = ctx.vanilla("campaign_map_attrition_damages_tables")
    m = ctx.cfg_get("supply.zero_attrition_mult")
    return t.new("apoc3k_supply", [dict(r, percent_unit_damage=float(r["percent_unit_damage"]) * m)
                                   for r in t.rows if r["key"] in ("attrition_morale", "attrition_morale_very_low")])
