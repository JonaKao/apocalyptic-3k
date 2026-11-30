"""Module 7 payload (and AI-2): the "supply line severed" force effect bundles.

Two bundles so the AI gets a softer drain (a one-turn reaction window). The supply effect is
the one CA's council events use to drain a force anywhere (3k_dlc07_issue_hostile_*).
checks/f07_supply_line_db.py recomputes these rows.
"""
from gen_db import generator

SUPPLY = "3k_dlc07_effect_force_military_supplies_from_faction_council"
MOVE = "3k_main_effect_force_all_campaign_movement_range"
TEXT = {
    "human": ("Supply Line Severed",
              "Enemy forces stand between this army and friendly land. Supplies are running out fast."),
    "ai": ("Supply Line Severed",
           "Enemy forces stand between this army and friendly land. Supplies are running out."),
}


@generator
def supply_line_bundles(ctx):
    eb = ctx.vanilla("effect_bundles_tables")
    template = next(r for r in eb.rows if r["key"] == "3k_main_effect_bundle_military_supply_empty")
    jt = ctx.vanilla("effect_bundles_to_effects_junctions_tables")
    move = (ctx.cfg_get("interdiction.movement_mult") - 1) * 100
    bundles, effects = [], []
    for who in ("human", "ai"):
        key = f"apoc3k_bundle_supply_line_severed_{who}"
        title, desc = TEXT[who]
        bundles.append(dict(template, key=key, localised_title=title, localised_description=desc,
                            ui_icon="military_supplies.png", bundle_target="force",
                            icon_supplement_colour_type="negative", show_in_generic_bundle_display="true"))
        drain = ctx.cfg_get(f"interdiction.drain_{who}")
        effects.append({"effect_bundle_key": key, "effect_key": SUPPLY, "effect_scope": "force_to_force_own",
                        "value": drain, "advancement_stage": "start_turn_completed"})
        effects.append({"effect_bundle_key": key, "effect_key": MOVE, "effect_scope": "force_to_force_own",
                        "value": move, "advancement_stage": "start_turn_completed"})
    return [eb.new("apoc3k_supply_line", bundles), jt.new("apoc3k_supply_line", effects)]
