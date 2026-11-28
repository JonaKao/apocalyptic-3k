"""Modules 4 and 5 DB: broken units stay broken, pursuit hits harder, and the two hidden
battle abilities (rout slaughter, command collapse). checks/f05_rout_db.py recomputes it.
"""
from gen_db import generator
from dbgen.abilities import hidden_ability, merge, to_tables


@generator
def rally_rules(ctx):
    t = ctx.vanilla("_kv_morale_tables")
    want = {"shatter_after_rout_count": ctx.cfg_get("rout.rally_shatter_after_routs"),
            "shatter_after_first_rout_if_casulties_higher_than": ctx.cfg_get("rout.shatter_first_rout_casualties"),
            "shatter_after_second_rout_if_casulties_higher_than": ctx.cfg_get("rout.shatter_second_rout_casualties")}
    out = [t.new("apoc3k_rout", [dict(r, value=want[r["key"]]) for r in t.rows if r["key"] in want])]
    kr = ctx.vanilla("_kv_rules_tables")
    m = ctx.cfg_get("rout.pursuit_charge_bonus_mult")
    out.append(kr.new("apoc3k_rout", [dict(r, value=float(r["value"]) * m) for r in kr.rows
                                      if r["key"] == "pursuit_charge_bonus_modifier"]))
    return out


@generator
def rout_abilities(ctx):
    slaughter = hidden_ability(
        ctx, "apoc3k_ability_rout_slaughter", 3,
        {("stat_melee_defence", "mult"): ctx.cfg_get("rout.melee_defence_mult"),
         ("stat_armour", "mult"): ctx.cfg_get("rout.armour_mult"),
         ("scalar_speed", "mult"): ctx.cfg_get("rout.speed_mult"),
         ("stat_missile_block_chance", "mult"): ctx.cfg_get("rout.missile_block_mult")})
    collapse = hidden_ability(
        ctx, "apoc3k_ability_command_collapse", 4,
        {("stat_melee_defence", "mult"): ctx.cfg_get("decapitation.melee_defence_mult"),
         ("scalar_bracing", "mult"): ctx.cfg_get("decapitation.charge_resist_mult"),
         ("stat_morale", "add"): ctx.cfg_get("decapitation.morale_penalty")},
        duration=ctx.cfg_get("decapitation.duration_s"))
    return to_tables(ctx, "apoc3k_rout", merge(slaughter, collapse))
