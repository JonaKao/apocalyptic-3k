"""Module 2 DB: faster, more lethal fire, and the two hidden battle fire abilities.

checks/f04_fire_db.py recomputes all of it.
"""
from gen_db import generator
from dbgen.abilities import hidden_ability, merge, to_tables


@generator
def fire_values(ctx):
    sp = ctx.cfg_get("fire.spread_mult")
    ig = ctx.cfg_get("fire.ignition_mult")
    dmg = ctx.cfg_get("fire.burn_damage_mult")
    rules = {
        "vegetation_propagation_chance": lambda v: min(1.0, v * sp),
        "vegetation_propagate_chance_from_smoke_to_fire": lambda v: min(1.0, v * sp),
        "vegetation_propagation_frequency": lambda v: v / sp,  # ticks between spreads
        "flammable_object_propagation_frequency": lambda v: v / sp,
        "fire_propagation_distance": lambda v: v * sp,
        "fire_intensity_increase": lambda v: v * sp,
        "vegetation_catch_fire_chance": lambda v: min(1.0, v * ig),
        "ground_ignition_damp_modifier": lambda v: v / ig,
        "building_ignition_damp_modifier": lambda v: v / ig,
        "smoking_ignition_threshold_percentage": lambda v: v / ig,
        "fire_damage_building_modifier": lambda v: v * dmg,
    }
    t = ctx.vanilla("_kv_fire_values_tables")
    rows = [dict(r, value=rules[r["key"]](float(r["value"]))) for r in t.rows if r["key"] in rules]
    out = [t.new("apoc3k_fire", rows)]
    if ctx.cfg_get("fire.fire_damages_troops"):
        kr = ctx.vanilla("_kv_rules_tables")
        out.append(kr.new("apoc3k_fire", [dict(r, value=0.0) for r in kr.rows
                                          if r["key"] == "fire_damage_only_applies_to_siege_equipment"]))
    return out


@generator
def ground_flammability(ctx):
    """Grass and scrub catch and carry fire, not just dense forest."""
    t = ctx.vanilla("ground_types_tables")
    changes = {"grass": {"burn_rate": ctx.cfg_get("fire.grass_burn_rate"),
                         "minimum_threshold": ctx.cfg_get("fire.grass_min_threshold")},
               "scrub": {"minimum_threshold": ctx.cfg_get("fire.scrub_min_threshold")},
               "wooden_floor": {"minimum_threshold": ctx.cfg_get("fire.wood_min_threshold")}}
    return t.new("apoc3k_fire", [dict(r, **changes[r["type"]]) for r in t.rows if r["type"] in changes])


VANILLA_FIRE_PHASE = "3k_main_vegetation_fire_spread"


def vanilla_fire(ctx):
    """(fatigue_change_ratio, morale add) of the engine's burning-ground phase."""
    ph = next(r for r in ctx.vanilla("special_ability_phases_tables").rows if r["id"] == VANILLA_FIRE_PHASE)
    morale = next(r for r in ctx.vanilla("special_ability_phase_stat_effects_tables").rows
                  if r["phase"] == VANILLA_FIRE_PHASE and r["stat"] == "stat_morale")
    return float(ph["fatigue_change_ratio"]), float(morale["value"])


@generator
def ground_fire_effects(ctx):
    """Units standing in burning ground: harder morale shock, more fatigue."""
    ratio, morale = vanilla_fire(ctx)
    ph = ctx.vanilla("special_ability_phases_tables")
    se = ctx.vanilla("special_ability_phase_stat_effects_tables")
    phase = [dict(r, fatigue_change_ratio=ratio * ctx.cfg_get("fire.fatigue_mult"))
             for r in ph.rows if r["id"] == VANILLA_FIRE_PHASE]
    stat = [dict(r, value=morale * ctx.cfg_get("fire.ground_morale_mult"))
            for r in se.rows if r["phase"] == VANILLA_FIRE_PHASE and r["stat"] == "stat_morale"]
    return [ph.new("apoc3k_fire_ground", phase), se.new("apoc3k_fire_ground", stat)]


@generator
def fire_abilities(ctx):
    containment = hidden_ability(
        ctx, "apoc3k_ability_fire_containment", 1,
        {("stat_resistance_flame", "add"): ctx.cfg_get("fire.containment_fire_resist"),
         ("stat_morale", "add"): ctx.cfg_get("fire.containment_morale_bonus")},
        auto_deactivate=("engaged_in_melee", "unit_is_routing"),
        invalid_usage=("engaged_in_melee",), effect_type="positive")
    ratio, morale = vanilla_fire(ctx)
    shock = hidden_ability(  # same penalties as standing in burning ground
        ctx, "apoc3k_ability_fire_shock", 2,
        {("stat_morale", "add"): morale * ctx.cfg_get("fire.ground_morale_mult")},
        fatigue_ratio=ratio * ctx.cfg_get("fire.fatigue_mult"))
    return to_tables(ctx, "apoc3k_fire", merge(containment, shock))
