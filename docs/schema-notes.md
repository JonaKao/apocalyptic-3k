# Schema notes: what the spec names, and what the game really has

Verified on 2026-11-28 against the installed game (Steam build, Yellow Turbans DLC present),
using data extracted by `tools/extract_vanilla.py` into `vanilla/` (gitignored):
1,503 DB tables from `database.pack` as RPFM TSV (3K schema from RPFM v5.3.3) and 1,454 CA
Lua scripts from `data.pack`. API names come from CA's own scripts and, where CA never
calls a function, from the identifier strings of `Three_Kingdoms.exe`
(`vanilla/api/exe_identifiers.txt`). An exe identifier proves the name exists in the
engine, **not** which object it belongs to or its arguments; such rows say
"binding unverified" and need the in-game test in `docs/ingame-tests.md`.

`checks/f01_schema.py` re-verifies every name in the table below against `vanilla/`.

## Big findings (read these first)

1. **Army supplies are "military force morale" internally.** `campaign_variables_tables`
   holds `military_force_morale_max` (100), `_starting_value` (60), `_low_level` (30). CA's
   own "army low on supplies" check reads `military_force:morale()`. Supply drain per turn
   comes from effect bundles using `3k_main_effect_force_military_supplies_*` effects
   (e.g. `3k_main_effect_bundle_foreign_land_at_war_normal` = -30). Faction variants exist too (`_kong_rong`, `_yellow_turban`, dlc05 bandits +10/+5); all of them must be scaled. Vanilla hostile drain is
   already -20/-30/-40 depending on difficulty, **higher than the spec's 15-20**: those
   effect values are probably not the per-turn number the UI shows. The mod therefore
   scales them with a multiplier from config instead of writing the spec's absolute numbers.
2. **Fervour key differs, and it only runs in the Mandate of Heaven campaign.** The real
   regional key is `3k_dlc04_pooled_resource_fervour_regional` (0-100). The faction-level
   `3k_dlc04_pooled_resource_fervour` is 0-600. The 190 CE main campaign disables both
   (`3k_campaign_global_events.lua`), so Module 10 only does anything in Mandate of Heaven
   (dlc04) unless it also re-enables fervour in other campaigns.
3. **Only one Yellow Turban subculture exists:** `3k_main_subculture_yellow_turban`.
   `3k_dlc04_subculture_yellow_turban` does not exist.
4. **Unit sizes.** DB entity counts are the Ultra baseline (most infantry 160, most cavalry 40; general bodyguards are not scaled),
   scaled down by the player's unit-size option (`scale_num_composed_entities`). The spec's
   "Extreme 240/60" is therefore what 1.5x gives, not the vanilla size. Module 1 multiplies the vanilla counts by the config scale (1.5x gives
   240/60, 2.0x gives 320/80). There is no DB table of unit-size multipliers: it is an
   engine option.
5. **Battle scripts cannot apply effect bundles to units.** No battle-side
   effect-bundle API exists in CA's scripts or the exe. Substitutes: hidden unit abilities
   (`unit_abilities_tables` with `is_hidden_in_ui`, `special_ability_phase_stat_effects_tables`)
   triggered with `perform_special_ability`. Where that is impossible, direct unit-controller
   calls: `morale_behavior_rout` (no rally), `kill` / kill-proportion, `change_fatigue_amount`,
   `change_move_speed`. Each needs an in-game test.
6. **Fire.** Fire spread lives in `_kv_fire_values_tables` and `ground_types_tables`
   (`burn_rate`, `minimum_threshold`). The only fire-related script names are exe
   identifiers (`change_on_fire`, `change_immune_to_catching_fire`,
   `change_immune_to_fire_damage`). There is no "fire buildup" API, so containment uses
   those plus a hidden containment ability.
7. **Campaign events.** `CharacterTurnStart`, `FactionTurnStart` and `GarrisonOccupiedEvent`
   are used by CA. `CharacterFinishedMovingEvent` exists in the exe but CA never uses it.
   `BattleCompleted` is used by CA, but casualty data comes from `CampaignBattleLoggedEvent`
   (`context:log_entry()`). There is no "sacked" event: sacking is an occupation decision
   on `GarrisonOccupiedEvent`, and razing has `SettlementRazed`.
8. **No supply-related CAI variables.** `cai_variables_tables` (240 rows) has nothing on
   supply, attrition or season. The AI-1 intent is carried by the Lua guardrails (AI-3)
   plus generic risk/aggression variables, chosen in F06.
9. **Mod script loading.** CA's `lib_mod_loader.lua` loads `script/_lib/mod/`, then
   `script/campaign/mod/` (campaign) or `script/battle/mod/` (battle). Only in campaign does
   it then call `core:execute_mods(context)` (on `FirstTickAfterWorldCreated`), which runs the
   function named after each file. In battle it only calls `core:load_mods`, and nothing in
   vanilla shows the per-file function being run there. So battle scripts must start their
   work when the file loads, not in that function. The config is packed per Workshop
   pack as `script/_lib/mod/apoc3k_config_<pack>.lua`, split from `config/config.lua`
   (tools/packs.py); since 2026-12-01 the mod ships as four packs whose shared files
   (core, battle helpers, battle entry point) are byte-identical at the same path.
10. **Logging.** CA's `ModLog()` opens `lua_mod_log.txt` with "w" (truncating it) on its first
   call in every script environment, so battle lines would vanish when the campaign starts.
   The mod therefore appends to `lua_mod_log.txt` itself (`io.open(..., "a")`) and also
   echoes each line to the dev console with `out()`.

## Name table

| Spec item | Status | Kind | Real name(s) | Evidence / note |
|---|---|---|---|---|
| land_units_templates_tables | confirmed | table | land_units_templates_tables | columns land_unit, composed_entity, num_composed_entities, hp_pool, scale_num_composed_entities |
| num_composed_entities (Num Composed Entities) | confirmed | table | land_units_templates_tables | column `num_composed_entities`; hp_pool must scale with it |
| unit size multiplier (_kv_rules) | absent | - | - | engine option (exe `unit_scale_multiplier`, `query_model():unit_scale_multiplier()`), no DB table; scale the template counts instead |
| formation spacing | confirmed | kv | _kv_rules_tables.entity_formation_spacing | plus `land_units_tables.spacing` per unit |
| reinforcement radius (campaign) | confirmed | kv | campaign_variables_tables.reinforcement_radius | vanilla 1.0 |
| reinforcement timer (battle) | absent | - | - | no kv key controls battle reinforcement arrival; campaign_variables autoresolver/ambush delays are not battle timers (decision recorded) |
| _kv_rules | confirmed | table | _kv_rules_tables | also _kv_fire_values_tables, _kv_fatigue_tables, _kv_morale_tables |
| fire spread velocity / radius | confirmed | kv | _kv_fire_values_tables.fire_propagation_distance, _kv_fire_values_tables.vegetation_propagation_chance, _kv_fire_values_tables.vegetation_propagation_frequency, _kv_fire_values_tables.fire_intensity_increase | frequency is ticks between spreads, so lower is faster |
| fire ignition thresholds | confirmed | kv | _kv_fire_values_tables.vegetation_catch_fire_chance, _kv_fire_values_tables.ground_ignition_damp_modifier, _kv_fire_values_tables.building_ignition_damp_modifier, _kv_fire_values_tables.smoking_ignition_threshold_percentage | vanilla 0.2 / 0.5 / 0.25 / 0.5; lower damp and threshold means easier ignition |
| fire burn damage | confirmed | kv | _kv_fire_values_tables.fire_damage_building_modifier, _kv_rules_tables.fire_damage_only_applies_to_siege_equipment | the second key is 1.0 in vanilla, so fire hurts troops only if it is 0 |
| ground flammability table | confirmed | table | ground_types_tables | columns burn_rate, minimum_threshold (grass 0.7/0, scrub 1.0/55, forest 1.0/55, wooden_floor 1.0/55) |
| fire morale / fatigue shock | substituted | db_key | special_ability_phases_tables.3k_main_vegetation_fire_spread | no fire-morale kv key; the engine's own burning-ground phase (stat_morale -10 add, fatigue_change_ratio 0.05, an additive ratio: 0.0 in 292 of 296 vanilla phases) is scaled; the building-fire shock ability uses the same values |
| melee_weapons_tables | confirmed | table | melee_weapons_tables | damage, ap_damage, bonus_v_* columns |
| battle_entities_tables | confirmed | table | battle_entities_tables | mass, charge_speed, run_speed |
| projectiles_tables | confirmed | table | projectiles_tables | muzzle_velocity, damage, ap_damage; no `morale_damage` column (see next row) |
| projectile morale_damage | absent | - | - | no such column; morale shock comes from casualties (`_kv_morale_tables.recent_casualties_*`) |
| melee evasion / shield block | confirmed | table | land_units_tables | melee_defence, shield (shield type key), plus `_kv_rules_tables` missile/shield coefficients |
| cavalry mass | confirmed | table | battle_entities_tables | `mass` column, rows whose entity is used by cavalry land units |
| charge_bonus | confirmed | table | land_units_tables | `charge_bonus` column; also `_kv_rules_tables.pursuit_charge_bonus_modifier` |
| rally threshold (post-rout) | confirmed | kv | _kv_morale_tables.shatter_after_rout_count, _kv_morale_tables.shatter_after_first_rout_if_casulties_higher_than, _kv_morale_tables.shatter_after_second_rout_if_casulties_higher_than, _kv_morale_tables.post_rally_no_rout_timer | vanilla shatter after 4 routs, or after the first if casualties > 35% |
| pursuit speed bonus | substituted | kv | _kv_rules_tables.pursuit_charge_bonus_modifier | no pursuit speed key; the routing debuff slows fleeing units instead |
| fatigue rates | confirmed | kv | _kv_fatigue_tables.running, _kv_fatigue_tables.charging, _kv_fatigue_tables.combat, _kv_fatigue_tables.shooting | multiply the positive accumulation rates |
| fatigue thresholds | confirmed | kv | _kv_fatigue_tables.threshold_tired, _kv_fatigue_tables.threshold_exhausted | vanilla 14200 / 29000 of max 36000 |
| unit_fatigue_effects (Tired/Exhausted penalties) | confirmed | table | unit_fatigue_effects_tables | rows (fatigue_level, stat, value), e.g. threshold_exhausted scalar_speed 0.70 |
| army supplies value | substituted | db_key | campaign_variables_tables.military_force_morale_max | supplies = force morale; read with `military_force:morale()` |
| supply max (100 -> 45-50) | confirmed | db_key | campaign_variables_tables.military_force_morale_max, campaign_variables_tables.military_force_morale_starting_value, campaign_variables_tables.military_force_morale_low_level | starting value must stay at or below max |
| hostile supply drain | confirmed | db_key | effects_tables.3k_main_effect_force_military_supplies_territory_hostile_or_not_own, effect_bundles_tables.3k_main_effect_bundle_foreign_land_at_war_normal | values in effect_bundles_to_effects_junctions_tables, -20 to -40 per difficulty |
| zero-supply attrition | confirmed | db_key | effect_bundles_tables.3k_main_effect_bundle_military_supply_empty, effects_tables.3k_main_dummy_effect_attrition_military_supplies_severe | bundle applied when supplies reach 0 (junction value 1.0) |
| seasons_tables | confirmed | table | seasons_tables | season_spring, season_summer, season_harvest, season_autumn, season_winter |
| winter supply drain | confirmed | db_key | effect_bundles_tables.3k_main_effect_bundle_campaign_ground_type_winter, effect_bundles_tables.3k_main_effect_bundle_campaign_ground_type_winter_mild | -25 / -10 via `3k_main_effect_force_military_supplies_from_winter`; regional via season_province_effect_bundles_tables |
| cai_variables_tables | confirmed | table | cai_variables_tables | 240 rows, none about supply/attrition/season (see finding 8) |
| effect_bundles_tables | confirmed | table | effect_bundles_tables | bundle_target column (force, region, faction, character) |
| effect_bundles_to_effects_junctions_tables | confirmed | table | effect_bundles_to_effects_junctions_tables | effect_bundle_key, effect_key, effect_scope, value, advancement_stage |
| region effect bundle api | confirmed | api | apply_effect_bundle, remove_effect_bundle, modify_region | `cm:modify_region(key):apply_effect_bundle(bundle, turns)` pattern in CA scripts |
| force effect bundle api | confirmed | api | apply_effect_bundle, remove_effect_bundle, modify_military_force | `cm:modify_military_force(force):apply_effect_bundle(...)` |
| 3k_dlc04_fervor | substituted | db_key | pooled_resources_tables.3k_dlc04_pooled_resource_fervour_regional | regional 0-100; only active in Mandate of Heaven (finding 2) |
| pooled_resource_manager() | substituted | api | pooled_resources, get_modify_pooled_resource_manager | read with `region:pooled_resources():resource(key):value()` (dlc04_faction_yellow_turban_fervour.lua) |
| yt subculture main | confirmed | db_key | cultures_subcultures_tables.3k_main_subculture_yellow_turban | culture 3k_main_chinese |
| yt subculture dlc04 | absent | - | - | `3k_dlc04_subculture_yellow_turban` does not exist in cultures_subcultures_tables |
| CharacterTurnStart | confirmed | event | CharacterTurnStart | used in 4 CA scripts |
| CharacterFinishedMovingEvent | substituted | event | CharacterFinishedMovingEvent, CharacterTurnStart | exe identifier only, CA never uses it (unverified): listen to it but also re-evaluate on CharacterTurnStart, so the logic works even if it never fires |
| BattleCompleted | confirmed | event | BattleCompleted, CampaignBattleLoggedEvent | casualties via CampaignBattleLoggedEvent `context:log_entry()` |
| FactionTurnStart | confirmed | event | FactionTurnStart | used in 97 CA scripts |
| sack event | substituted | event | GarrisonOccupiedEvent | no sack event; inspect the occupation decision in the context |
| raze event | substituted | event | SettlementRazed | exe identifier only |
| adjacent_region_list | confirmed | api | adjacent_region_list | exe identifier; region interface |
| region_list | confirmed | api | region_list | faction interface |
| is_human | confirmed | api | is_human | faction interface, exe identifier |
| army position | confirmed | api | logical_position_x, logical_position_y | character interface |
| current season | confirmed | api | season | `cm:query_model():season()` returns e.g. "season_winter" |
| battle_manager | confirmed | script | _lib/lib_battle_manager.lua | `get_bm()` |
| battle timer | confirmed | api | repeat_callback, remove_process | `bm:repeat_callback(fn, ms, name)` |
| unit is_in_melee | confirmed | api | is_in_melee | used in lib_battle_script_unit.lua |
| unit is_routing | confirmed | api | is_routing, is_shattered | used in CA battle scripts (29 / 8 calls) |
| unit position | confirmed | api | position, distance | `unit:position()` returns a battle_vector with :distance() |
| building fire api | substituted | api | change_on_fire, change_immune_to_catching_fire, buildings | exe identifiers, binding unverified; no fire-buildup reduction exists |
| battle unit effect mechanism | substituted | api | perform_special_ability, morale_behavior_rout, change_fatigue_amount, change_move_speed | hidden abilities via unit_abilities_tables `is_hidden_in_ui`; binding of change_move_speed unverified |
| general death detection | confirmed | api | is_commander_alive, is_commanding_unit, number_of_men_alive | CA's engagement monitor uses `army:is_commander_alive()` |
| retinue mapping (battle) | substituted | api | units, unique_ui_id | no battle API links units to their general; use army unit order (each general's card followed by their units), checked at battle start and logged for in-game verification |
| ai general move order | confirmed | api | goto_location, withdraw, take_control, release_control | unitcontroller via `army:create_unit_controller()` |
| campaign move order | confirmed | api | walk_to, move_to | exe identifiers; binding (modify_character) unverified |
| campaign stance change | substituted | api | change_stance | exe identifier; stance key MILITARY_FORCE_ACTIVE_STANCE_TYPE_SET_CAMP appears in CA scripts |
| cm:model() | substituted | api | query_model, modify_model | `cm:model()` is used in no CA script; use `cm:query_model()` (read, 351 uses) and `cm:modify_model()` (write, 842 uses) |
| column template counts | confirmed | column | land_units_templates_tables.num_composed_entities, land_units_templates_tables.hp_pool, land_units_templates_tables.scale_num_composed_entities | Module 1 |
| column unit stats | confirmed | column | land_units_tables.melee_defence, land_units_tables.charge_bonus, land_units_tables.shield, land_units_tables.spacing, land_units_tables.category, land_units_tables.class | Modules 1, 3 |
| column entities | confirmed | column | battle_entities_tables.mass, battle_entities_tables.charge_speed, battle_entities_tables.run_speed, mounts_tables.entity, composed_entities_tables.mount, composed_entities_tables.man | cavalry mass is on the mount's battle entity |
| column weapons | confirmed | column | melee_weapons_tables.damage, melee_weapons_tables.ap_damage, projectiles_tables.muzzle_velocity, projectiles_tables.damage, projectiles_tables.ap_damage | Module 3 |
| column ground | confirmed | column | ground_types_tables.burn_rate, ground_types_tables.minimum_threshold | Module 2 |
| column effects junction | confirmed | column | effect_bundles_to_effects_junctions_tables.effect_bundle_key, effect_bundles_to_effects_junctions_tables.effect_key, effect_bundles_to_effects_junctions_tables.effect_scope, effect_bundles_to_effects_junctions_tables.value, effect_bundles_tables.bundle_target | used by every new apoc3k bundle |
| column abilities | confirmed | column | unit_abilities_tables.is_hidden_in_ui, special_ability_phase_stat_effects_tables.stat, special_ability_phase_stat_effects_tables.value, special_ability_phase_stat_effects_tables.how, special_ability_phases_tables.duration | battle effect substitute |
| column fatigue effects | confirmed | column | unit_fatigue_effects_tables.fatigue_level, unit_fatigue_effects_tables.stat, unit_fatigue_effects_tables.value | Module 6 |
| core add_listener | confirmed | api | add_listener | `core:add_listener(name, event, condition, callback, persistent)` in lib_mod_loader.lua and CA campaign scripts |
| core is_battle / is_campaign | confirmed | api | is_battle, is_campaign | `core:is_campaign()` / `core:is_battle()` select the branch in lib_mod_loader.lua |
| battle one-shot timer | confirmed | api | callback | `battle_manager:callback(fn, ms, name)` defined at lib_battle_manager.lua:1219 (377 CA uses) |
| mod constructor in battle | absent | - | - | battle branch of lib_mod_loader.lua calls only core:load_mods, not execute_mods; battle scripts start at file load |
| dev console output | confirmed | api | out | `out(text)` used throughout CA scripts |
| column spacing table (F3) | confirmed | column | unit_spacings_tables.close_formation_spacing_horizontal, unit_spacings_tables.close_formation_spacing_vertical, unit_spacings_tables.loose_formation_spacing_horizontal, unit_spacings_tables.loose_formation_spacing_vertical | referenced by land_units_tables.spacing; all *_horizontal / *_vertical columns scaled |
| column shields (F3) | confirmed | column | unit_shield_types_tables.missile_block_chance, unit_shield_types_tables.shield_defence_value | referenced by land_units_tables.shield |
| column templates per class (F3) | confirmed | column | land_units_tables.class, mounts_tables.entity, campaign_variables_tables.variable_key | class com = general units, not scaled |
| kv casualty morale (F3) | confirmed | kv | _kv_morale_tables.recent_casualties_penalty_10, _kv_morale_tables.extended_casualties_penalty_50 | all recent_/extended_casualties_penalty_* keys scaled |
| kv fatigue historical (F3) | confirmed | kv | _kv_fatigue_tables.combat_historical_mode, _kv_fatigue_tables.running_historical_mode | Records mode rates scaled too |
| unit controller (F4) | confirmed | api | create_unit_controller, add_units, release_control | `army:create_unit_controller()`, `uc:add_units(unit)` in lib_battle_misc.lua |
| trigger ability (F4) | confirmed | api | perform_special_ability | `uc:perform_special_ability(key, unit)` in CA's 3k_cpu_benchmark / siege_benchmark scripts |
| unit identity and state (F4) | confirmed | api | unique_ui_id, number_of_men_alive, is_shattered, distance_xz | lib_battle_script_unit.lua, lib_battle_misc.lua |
| building position (F4) | confirmed | api | buildings, central_position | `bm:buildings():item(i):central_position()` in lib_battle_misc.lua:1610 |
| building fire state (F4) | substituted | api | on_fire, burning, IsOnFire, change_on_fire | exe identifiers only, binding unverified. In-game test 2026-11-30: `on_fire` is NOT bound on battle buildings. Game crash 2026-12-02 (historical battle, ~1 s after the fire scan started) after calling the unlisted names: the script now calls a candidate (and change_on_fire) only if the building's metatable (as in lib_battle_manager.lua:86) lists it, and otherwise logs the real methods once |
| ability flags (F4) | confirmed | db_key | special_ability_invalid_usage_flags_tables.engaged_in_melee, special_ability_invalid_usage_flags_tables.unit_is_routing | used as auto-deactivate / invalid-usage flags for the mod's hidden abilities |
| ability stats (F4) | confirmed | db_key | modifiable_unit_stats_tables.stat_resistance_flame, modifiable_unit_stats_tables.stat_morale, modifiable_unit_stats_tables.stat_melee_defence, modifiable_unit_stats_tables.stat_armour, modifiable_unit_stats_tables.scalar_speed | stat keys for special_ability_phase_stat_effects |
| hidden ability template (F4) | confirmed | db_key | unit_special_abilities_tables.3k_dlc04_ability_heavenly_grace, unit_abilities_tables.3k_dlc04_ability_heavenly_grace | rows copied for the mod's hidden abilities (tools/dbgen/abilities.py) |
| ground fire positions (F4) | absent | - | - | burning ground is engine-internal; no script API lists burning terrain cells, so open-terrain containment and the "negative fire buildup projectile" test are not possible from script |
| ability phase behaviour columns (F4) | confirmed | column | special_ability_phases_tables.cant_move, special_ability_phases_tables.unbreakable, special_ability_phases_tables.freeze_fatigue, special_ability_phases_tables.fatigue_change_ratio | set explicitly to neutral for every mod ability (the heavenly_grace template roots its targets) |
| general units (F5) | confirmed | api | unit_class | `unit:unit_class() == "com"` identifies generals in 3k_battle_advice_unit_manager.lua |
| player side (F5) | confirmed | api | local_alliance | `bm:local_alliance()` used by lib_battle_manager.lua get_player_alliance_num |
| unit hit points (F5) | confirmed | api | unary_hitpoints | 0..1 share of the unit's hit points, lib_battle_script_unit.lua |
| move order (F5) | confirmed | api | goto_location, release_control | `uc:goto_location(pos, should_run)` in CA battle scripts |
| battle vector (F5) | confirmed | api | get_x, get_z | `v(x, z)` constructor and `:get_x()` / `:get_z()` in CA's battle libs |
| BAI commander self-preservation (F5) | absent | - | - | battle_ai_parameters_tables holds only deployment, duel and retreat-ratio parameters; no commander-preservation weight; AI-4 is carried by the scripted retreat |
| morale halving (F5) | substituted | db_key | modifiable_unit_stats_tables.stat_morale | vanilla abilities only ever use stat_morale with "add" (45 rows); command collapse uses a flat cut (decapitation.morale_penalty) |
| shield block stat (F5) | confirmed | db_key | modifiable_unit_stats_tables.stat_missile_block_chance | used by 23 vanilla ability phases; rout slaughter sets it x0 |
| bracing (F5) | confirmed | db_key | modifiable_unit_stats_tables.scalar_bracing | "charge resistance" for command collapse; 16 vanilla abilities use it with mult |
| zero-supply attrition (F6) | confirmed | db_key | campaign_map_attrition_damages_tables.attrition_morale, campaign_map_attrition_damages_tables.attrition_morale_very_low | % unit damage per turn; only attrition_morale_very_low is referenced by a vanilla attrition (very_low_morale, i.e. 0 supplies: 20% -> 30%); attrition_morale is referenced by none, so its x1.5 is probably inert |
| campaign movement effect (F6) | confirmed | db_key | effects_tables.3k_main_effect_force_all_campaign_movement_range | % movement range; vanilla uses it with force_to_force_own (YT foreign land); winter uses the winter bundle's province_to_force_any_provincewide scope (pairing unverified) |
| battle morale / fatigue effects (F6) | confirmed | db_key | effects_tables.3k_main_effect_unit_stats_morale_abs, effects_tables.3k_main_effect_force_begin_fatigue_3 | vanilla's empty-supplies bundle already has morale_abs -8 (force_to_force_own): scaled x1.5 in the same scope; begin_fatigue_3 added with its vanilla scope army_to_army_own. The junction's primary key is (effect_bundle_key, effect_key), scope is not part of it |
| winter province bundles (F6) | confirmed | table | season_province_effect_bundles_tables | winter bundle in 61 provinces, mild winter in 23 (northern/central China) |
| dry-season battle flammability (F6) | absent | - | - | no DB link from campaign season to battle fire: battle_weather_types_tables has no flammability, fire kv values are global; battle scripts cannot change kv values |
| CAI supply / attrition weights (F6) | absent | - | - | none of the 240 cai_variables concern supply, attrition, seasons or fervour |
| campaign lists (F7) | confirmed | api | num_items, item_at | 0-based lists in CA campaign scripts (365 / 363 uses) |
| factions and forces (F7) | confirmed | api | faction_list, military_force_list, is_armed_citizenry, has_general, general_character, has_military_force, military_force | CA campaign scripts (e.g. 3k_campaign_faction_council_world_data_queries.lua) |
| army region (F7) | confirmed | api | has_region, region, owning_faction | `force:general_character():region()`, guarded by has_region (CA scripts) |
| army supplies value (F7) | confirmed | api | morale | `force:morale()` is the supply value (faction council low-supplies issue) |
| settlement position (F7) | substituted | api | settlement, display_position_x, logical_position_x | CA reads settlement:display_position_x(); the mod tries logical_position (character space) first and logs which one works; coordinate scale of the interdiction radii needs in-game tuning |
| diplomacy helpers (F7) | confirmed | api | is_at_war_with, is_allied_to | `diplomacy_manager:is_at_war_with(a, b)` / `:is_allied_to(a, b)` in 3k_campaign_diplomacy_manager.lua (alliance = treaty_components_alliance) |
| force effect bundles (F7) | confirmed | api | has_effect_bundle, apply_effect_bundle, remove_effect_bundle | `cm:modify_military_force(force):apply_effect_bundle(key, 0)`, 0 = until removed |
| supply drain effect (F7) | confirmed | db_key | effects_tables.3k_dlc07_effect_force_military_supplies_from_faction_council | CA's council issues drain a force anywhere with it (force_to_force_own, -10 / -15) |
| battle events (F8) | confirmed | event | PendingBattle, BattleCompleted, GarrisonOccupiedEvent, SettlementRazed | PendingBattle / BattleCompleted / GarrisonOccupiedEvent in CA scripts; SettlementRazed exe-only (unverified context: region() tried, then garrison_residence()) |
| pending battle sides (F8) | confirmed | api | pending_battle, attacker, defender | `cm:query_model():pending_battle():defender():military_force()` in 3k_campaign_interventions.lua |
| battle reinforcements (F8) | confirmed | api | secondary_attackers, secondary_defenders | `pending_battle:secondary_attackers():item_at(i):military_force()` in lib_campaign_pending_battle_cache.lua |
| captured settlement region (F8) | confirmed | api | garrison_residence | `context:garrison_residence():region()` in dlc04_campaign_global_events.lua |
| men in a force (F8) | substituted | api | unit_list, number_of_men | CA reads force:unit_list() but never unit:number_of_men() (exe identifier, unverified); the script logs once if it is missing |
| region effect bundles (F8) | confirmed | api | modify_region, apply_effect_bundle | `cm:modify_region(key):apply_effect_bundle(bundle, turns)`; a turn count makes the engine count it down and save it |
| devastation scopes (F8) | confirmed | db_key | campaign_effect_scopes_tables.region_to_force_any, campaign_effect_scopes_tables.region_to_province_own, campaign_effect_scopes_tables.region_to_region_own | region_to_force_any reaches every army in the region (own and enemy); vanilla uses supplies_from_faction_support and replenishment_faction with region_to_force_own |
| devastation effects (F8) | confirmed | db_key | effects_tables.3k_main_effect_force_military_supplies_from_faction_support, effects_tables.3k_main_effect_replenishment_faction, effects_tables.3k_main_effect_province_food_mod, effects_tables.3k_main_effect_economy_gdp_mod_all | supply drain, -50% replenishment, -40% food, -40% income (gdp) |
| sack event (F8) | absent | - | - | 3K has no "sacked" event and GarrisonOccupiedEvent does not expose the occupation decision (occupy / loot); see decision |
| regional fervour read (F9) | confirmed | api | pooled_resources, resource, value, subculture | `region:pooled_resources():resource(key):value()` in dlc04_faction_ceos_lu_zhi.lua; `faction:subculture()` in CA scripts |
| fervour drain offset effect (F9) | confirmed | db_key | effects_tables.3k_main_effect_force_military_supplies_territory_hostile_or_not_own | positive values cancel part of the hostile drain; only acts in hostile land (vanilla foreign-land bundles) |
| AI guardrail calls (F10) | substituted | api | walk_to, change_stance, is_besieging, active_stance | walk_to and change_stance are exe identifiers only (CA never moves AI armies or changes stances by script); is_besieging is used once and active_stance in 3k_campaign_interventions.lua; both orders pcall'ed, a missing move logs once and the army makes camp |
| encampment stance (F10) | confirmed | event | MILITARY_FORCE_ACTIVE_STANCE_TYPE_SET_CAMP | stance key compared in 3k_campaign_interventions.lua |
| lua log file | confirmed | script | _lib/lib_mod_loader.lua | `ModLog()` writes `lua_mod_log.txt` in the game folder (truncates per environment); the mod appends to the same file itself |
