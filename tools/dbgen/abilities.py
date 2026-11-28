"""Helper: hidden self-target unit abilities, the battle stand-in for effect bundles.

There is no battle-side effect-bundle API in 3K (docs/schema-notes.md finding 5). A battle
"effect" is therefore a hidden ability that every land unit owns and that the battle script
triggers with uc:perform_special_ability(key, unit). It lasts battle.effect_duration_s and
is re-triggered every scan while its condition holds.

Rows are copied from CA's own 3k_dlc04_ability_heavenly_grace (a hidden-capable debuff with
a single phase) and changed so the ability: targets only the unit itself, never interrupts
orders, is unused by the AI, makes no sound, shows nothing, and needs no enabling effect.
"""
TEMPLATE = "3k_dlc04_ability_heavenly_grace"

# Every behavioural column is set explicitly so nothing leaks from the template
# (heavenly_grace roots its targets: cant_move = true). checks/abilities_common.py checks these.
NEUTRAL_ABILITY = {"supersedes_ability": "", "requires_effect_enabling": "false", "overpower_option": "",
                   "video": "", "is_unit_upgrade": "false", "is_hidden_in_ui": "true",
                   "is_hidden_in_custom_battle_selection": "true", "allow_multiple_selection_ui": "false"}
NEUTRAL_SPECIAL = {"num_uses": -1, "effect_range": 0.0, "affect_self": "true", "target_self": "true",
                   "num_effected_friendly_units": 0, "num_effected_enemy_units": 0,
                   "update_targets_every_frame": "false", "initial_recharge": 0.0,
                   "target_friends": "false", "target_enemies": "false", "target_ground": "false",
                   "target_intercept_range": 0.0, "assume_specific_behaviour": "",
                   "clear_current_order": "false", "wind_up_time": 0.0, "passive": "false",
                   "mana_cost": 0.0, "min_range": 0.0, "miscast_chance": 0.0,
                   "additional_melee_cp": 0.0, "additional_missile_cp": 0.0, "splash_attack_damage": 0,
                   "target_ground_under_allies": "false", "target_ground_under_enemies": "false",
                   "hp_cost_is_percentage": "false", "hp_cost": 0, "vortex_spawn_delay": 0.0,
                   "miscast_global_bonus": "false"}
BLANK_SPECIAL = ("ai_usage", "voiceover_state", "activated_projectile", "bombardment", "spawned_unit",
                 "vortex", "targetting_aoe", "passive_aoe", "active_aoe", "activation_effect",
                 "miscast_explosion", "spawn_proxy_vfx", "audio", "wind_up_stance",
                 "special_ability_display")
NEUTRAL_PHASE = {"requested_stance": "", "unbreakable": "false", "cant_move": "false",
                 "freeze_fatigue": "false", "fatigue_change_ratio": 0.0, "inspiration_aura_range_mod": 0.0,
                 "ability_recharge_change": 0.0, "hp_change_frequency": 0.0, "heal_amount": 0,
                 "damage_chance": 0.0, "damage_amount": 0, "max_damaged_entities": -1,
                 "duplicated_heal_amount": 0, "resurrect": "false", "mana_regen_mod": 0.0,
                 "mana_max_depletion_mod": 0.0, "imbue_magical": "false", "imbue_ignition": 0,
                 "imbue_contact": "", "phase_display": "", "phase_audio": "", "recharge_time": -1.0,
                 "is_hidden_in_ui": "true", "affects_allies": "true", "affects_enemies": "false"}


def hidden_ability(ctx, key, offset, stats, auto_deactivate=(), invalid_usage=(),
                   fatigue_ratio=None, effect_type="negative", duration=None):
    """Return {table: [rows]} for one ability.

    key        mod ability key (apoc3k_...)
    offset     distinct small integer per ability, for a unique_id outside vanilla's range
    stats      {(stat, how): value}, how = "add" | "mult"
    duration   seconds; default battle.effect_duration_s (short, re-applied each scan)
    """
    assert key.startswith("apoc3k_")
    if duration is None:
        duration = ctx.cfg_get("battle.effect_duration_s")
    recharge = ctx.cfg_get("battle.ability_recharge_s")
    ua = next(r for r in ctx.vanilla("unit_abilities_tables").rows if r["key"] == TEMPLATE)
    usa = next(r for r in ctx.vanilla("unit_special_abilities_tables").rows if r["key"] == TEMPLATE)
    ph = next(r for r in ctx.vanilla("special_ability_phases_tables").rows if r["id"] == TEMPLATE)

    rows = {}
    rows["unit_abilities_tables"] = [dict(ua, key=key, effect_type=effect_type, **NEUTRAL_ABILITY)]
    usa_row = dict(usa, **NEUTRAL_SPECIAL)
    usa_row.update(key=key, active_time=duration, recharge_time=recharge,
                   unique_id=ctx.cfg_get("battle.unique_id_base") + offset)
    for c in BLANK_SPECIAL:
        if c in usa_row:
            usa_row[c] = ""
    rows["unit_special_abilities_tables"] = [usa_row]
    phase = dict(ph, **NEUTRAL_PHASE)
    phase.update(id=key, duration=duration, effect_type=effect_type)
    if fatigue_ratio is not None:
        phase["fatigue_change_ratio"] = fatigue_ratio
    rows["special_ability_phases_tables"] = [phase]
    rows["special_ability_to_special_ability_phase_junctions_tables"] = [
        {"order": 1, "special_ability": key, "phase": key}]
    rows["special_ability_phase_stat_effects_tables"] = [
        {"phase": key, "stat": stat, "value": value, "how": how} for (stat, how), value in stats.items()]
    rows["special_ability_to_auto_deactivate_flags_tables"] = [
        {"deactivate_flag": f, "special_ability": key} for f in auto_deactivate]
    rows["special_ability_to_invalid_usage_flags_tables"] = [
        {"invalid_usage_flag": f, "special_ability": key} for f in invalid_usage]
    rows["land_units_to_unit_abilites_junctions_tables"] = [
        {"ability": key, "land_unit": u["key"]} for u in ctx.vanilla("land_units_tables").rows]
    return rows


def merge(*parts):
    out = {}
    for p in parts:
        for t, rows in p.items():
            out.setdefault(t, []).extend(rows)
    return out


def to_tables(ctx, name, parts):
    """{table: rows} -> list of gen_db.Table named `name`."""
    return [ctx.vanilla(t).new(name, rows) for t, rows in sorted(parts.items()) if rows]
