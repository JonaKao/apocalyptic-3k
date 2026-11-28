"""Battle DB overrides: Module 1 (scale), Module 3 (lethality), Module 6 (fatigue).

Every value is vanilla x config/config.lua; checks/f03_battle_db.py recomputes them
independently. Output rows are full copies of the vanilla rows with only the scaled
columns changed, so the mod's table replaces vanilla's rows with the same key.
"""
from gen_db import generator

INFANTRY = ("inf_melee", "inf_ranged")
MISSILE_CATEGORIES = ("arrow", "artillery", "javelin", "sling", "axe")
FATIGUE_KEYS = ("charging", "combat", "running", "shooting",
                "combat_historical_mode", "running_historical_mode")


def mul(value, m, integer=False):
    x = float(value) * m
    return int(round(x)) if integer else x


@generator
def unit_scale(ctx):
    """Module 1: entity counts per the scale profile; hp pool in proportion."""
    profile = ctx.cfg_get("scale.profiles")[ctx.cfg_get("scale.profile")]
    units = {r["key"]: r for r in ctx.vanilla("land_units_tables").rows}
    templates = ctx.vanilla("land_units_templates_tables")
    out = []
    for r in templates.rows:
        u = units.get(r["land_unit"])
        if u is None or r["scale_num_composed_entities"] != "true" or int(r["num_composed_entities"]) <= 1:
            continue
        if u["category"] in INFANTRY:
            m = profile["infantry"]
        elif u["category"] == "cavalry" and u["class"] != "com":
            m = profile["cavalry"]
        else:
            m = profile["other"]
        if m == 1:
            continue
        n_old = int(r["num_composed_entities"])
        n_new = int(round(n_old * m))
        out.append(dict(r, num_composed_entities=n_new,
                        hp_pool=int(round(int(r["hp_pool"]) * n_new / n_old))))
    return templates.new("apoc3k_scale", out)


@generator
def unit_spacing(ctx):
    """Module 1: denser formations so the bigger units keep a workable frontage."""
    m = ctx.cfg_get("scale.spacing_mult")
    t = ctx.vanilla("unit_spacings_tables")
    rows = [{c: (mul(v, m) if c.endswith(("_horizontal", "_vertical")) else v) for c, v in r.items()}
            for r in t.rows]
    return t.new("apoc3k_spacing", rows)


@generator
def melee_weapons(ctx):
    """Module 3: higher melee damage and armour-piercing damage."""
    t = ctx.vanilla("melee_weapons_tables")
    dm, am = ctx.cfg_get("lethality.melee_damage_mult"), ctx.cfg_get("lethality.melee_ap_mult")
    return t.new("apoc3k_lethality", [dict(r, damage=mul(r["damage"], dm, True),
                                           ap_damage=mul(r["ap_damage"], am, True)) for r in t.rows])


@generator
def land_units(ctx):
    """Module 3: lower melee defence for all units; stronger cavalry charges."""
    t = ctx.vanilla("land_units_tables")
    dm = ctx.cfg_get("lethality.melee_defence_mult")
    cm = ctx.cfg_get("lethality.charge_bonus_mult")
    rows = []
    for r in t.rows:
        row = dict(r, melee_defence=mul(r["melee_defence"], dm, True))
        if r["category"] == "cavalry":
            row["charge_bonus"] = mul(r["charge_bonus"], cm, True)
        rows.append(row)
    return t.new("apoc3k_lethality", rows)


@generator
def shields(ctx):
    """Module 3: shields block less."""
    t = ctx.vanilla("unit_shield_types_tables")
    m = ctx.cfg_get("lethality.shield_mult")
    return t.new("apoc3k_lethality", [dict(r, missile_block_chance=mul(r["missile_block_chance"], m, True),
                                           shield_defence_value=mul(r["shield_defence_value"], m, True))
                                      for r in t.rows])


@generator
def projectiles(ctx):
    """Module 3: faster, harder-hitting missiles (bows, crossbows, artillery, thrown)."""
    t = ctx.vanilla("projectiles_tables")
    vm = ctx.cfg_get("lethality.missile_velocity_mult")
    dm = ctx.cfg_get("lethality.missile_damage_mult")
    am = ctx.cfg_get("lethality.missile_ap_mult")
    rows = [dict(r, muzzle_velocity=mul(r["muzzle_velocity"], vm), damage=mul(r["damage"], dm, True),
                 ap_damage=mul(r["ap_damage"], am, True))
            for r in t.rows if r["category"] in MISSILE_CATEGORIES]
    return t.new("apoc3k_lethality", rows)


@generator
def casualty_morale(ctx):
    """Module 3: casualties shock harder (projectiles have no morale_damage column)."""
    t = ctx.vanilla("_kv_morale_tables")
    m = ctx.cfg_get("lethality.casualty_morale_mult")
    rows = [dict(r, value=mul(r["value"], m)) for r in t.rows
            if r["key"].startswith(("recent_casualties_penalty", "extended_casualties_penalty"))]
    return t.new("apoc3k_lethality", rows)


@generator
def cavalry_entities(ctx):
    """Module 3: heavier, faster-charging horses (the battle entities mounts use)."""
    mounts = {r["entity"] for r in ctx.vanilla("mounts_tables").rows if r["entity"]}
    t = ctx.vanilla("battle_entities_tables")
    mm = ctx.cfg_get("lethality.cavalry_mass_mult")
    sm = ctx.cfg_get("lethality.charge_speed_mult")
    rows = [dict(r, mass=mul(r["mass"], mm), charge_speed=mul(r["charge_speed"], sm))
            for r in t.rows if r["key"] in mounts]
    return t.new("apoc3k_lethality", rows)


@generator
def fatigue(ctx):
    """Module 6: faster fatigue build-up; Tired / Very Tired / Exhausted penalties that keep getting steeper."""
    kv = ctx.vanilla("_kv_fatigue_tables")
    m = ctx.cfg_get("fatigue.accumulation_mult")
    out = [kv.new("apoc3k_fatigue", [dict(r, value=mul(r["value"], m)) for r in kv.rows
                                     if r["key"] in FATIGUE_KEYS])]
    fe = ctx.vanilla("unit_fatigue_effects_tables")
    want = {}
    for level in ("tired", "very_tired", "exhausted"):
        want[("threshold_" + level, "scalar_speed")] = ctx.cfg_get(f"fatigue.{level}_speed")
        want[("threshold_" + level, "stat_melee_defence")] = ctx.cfg_get(f"fatigue.{level}_defence")
    rows = [{"fatigue_level": k[0], "stat": k[1], "value": v} for k, v in want.items()]
    out.append(fe.new("apoc3k_fatigue", rows))
    return out


@generator
def reinforcements(ctx):
    """Module 1: wider campaign reinforcement radius so big multi-army battles form."""
    t = ctx.vanilla("campaign_variables_tables")
    m = ctx.cfg_get("scale.reinforcement_radius_mult")
    rows = [dict(r, value=mul(r["value"], m)) for r in t.rows if r["variable_key"] == "reinforcement_radius"]
    return t.new("apoc3k_battle", rows)
