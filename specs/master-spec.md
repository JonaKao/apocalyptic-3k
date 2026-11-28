# Master Specification: Apocalyptic Three Kingdoms (Total War: Three Kingdoms Overhaul)

Provided by the human on 2026-11-28. This file is the source of truth for scope. Where
schema discovery shows that a table, column, event or API named here does not exist in
the installed game, record the substitute with `aaf.py decide` and keep the intent.

## 1. Project Overview & Architectural Constraints

* Target Game: Total War: Three Kingdoms (Warscape Engine).
* Mod Architecture: Self-contained `.pack` mod built via RPFM (Rusted PackFile Manager), modifying only Relational Database Tables (`db/`) and Lua Scripts (`script/campaign/mod/` and `script/battle/mod/`).
* Hard Asset Constraints:
   * Zero custom 3D models, skeletons, animations, or custom UI frames. All mechanics must use existing particle effects, status icons, entity physics, and `effect_bundles_tables` hooks.
   * Keep the 3 Generals × 6 Units (21 cards) army structure intact to prevent UI overflow and Guanxi script breakage.
* Centralized Configuration: All numeric tuning constants (multipliers, thresholds, radii, AI grace scalars) must live in a single shared `config.lua` table so gameplay balance can be adjusted in one place without hunting through DB spreadsheets or logic files.
* Debugging & Logging: Output diagnostic logs to `lua_mod_log.txt` in the root game directory and wrap recurring Lua event callbacks in `pcall` so runtime errors never silently terminate the script thread.

## 2. Battle Modules (`db/` + `script/battle/mod/`)

### Module 1: Massive Battle Scale (`db/`)

* Objective: Increase battlefield headcount while respecting the engine's single-threaded simulation ceiling.
* Implementation:
   * Scale entity counts in `db/land_units_templates_tables` (`Num Composed Entities`) and corresponding `_kv_rules` unit-size multipliers from Extreme (`240` infantry / `60` cavalry) to 1.5x (`360` / `90`) as the baseline target, with an optional 2.0x (`480` / `120`) stress-test profile.
   * Scale unit spacing/frontage proportionally so dense formations do not stall pathfinding.
   * Tune campaign reinforcement radii and battle reinforcement timers so multi-army `42 vs. 42` engagements deploy onto the field rapidly.

### Module 2: Devastating Fire & Active Troop Containment (`db/` + `script/battle/mod/`)

* Objective: Turn battlefield fire into a fast-spreading, high-lethality hazard that idle/non-melee troops can actively contain.
* Database Layer:
   * Increase fire spread velocity, ignition radius, and burn damage per tick in `_kv_rules` and ground-type flammability tables.
   * Lower ignition thresholds for dry grass, scrubland, and wooden settlement structures so fire spreads beyond dense forests.
   * Increase morale shock and fatigue penalties for units standing inside or adjacent to active flames.
* Battle Lua Layer (`script/battle/mod/`):
   * Register a `1.0s` recurring timer via `battle_manager` scanning all active units.
   * Trigger Condition: `not unit:is_in_melee()` AND `not unit:is_routing()` AND unit position `(x, y)` is within containment radius `R` (configurable, ~`20–25m`) of active fire (burning buildings or burning ground zones).
   * Execution:
      * Buildings: Directly reduce building fire-damage buildup via exposed battle building API methods.
      * Open Terrain: Because terrain fire grids live in private C++ memory, test spawning an invisible negative-fire-buildup dummy projectile/ability at the unit's coordinates; if the engine clamps negative ground-fire deltas, fall back to applying a localized Fire Containment `effect_bundle` that mitigates fire-damage buildup and suppresses fire morale shock for nearby allied units.
   * Combat Lockout: Immediately remove containment effects the moment `unit:is_in_melee()` evaluates to `true`.

### Module 3: High-Lethality Combat (`db/`)

* Objective: Compress Time-to-Kill (TTK) and make every tactical clash decisive.
* Melee (`melee_weapons_tables`, `battle_entities_tables`): Increase base weapon damage and armor-piercing (AP) damage relative to entity HP; moderately reduce base melee evasion and shield block chances so front-line clashes resolve quickly.
* Missiles (`projectiles_tables`): Increase projectile velocity, base/AP damage, and `morale_damage` shock across bows, crossbows, and artillery.
* Cavalry Shock (`battle_entities_tables`): Increase cavalry entity `mass`, `charge_bonus`, and charge speed modifiers so heavy cavalry physically bowls through braced formations and devastates unbraced infantry on impact.

### Module 4: Lethal Rout Pursuits ("Massacre on the Run") (`db/` + `script/battle/mod/`)

* Objective: Preserve vanilla rout triggers, but make fleeing units defenseless and easily slaughtered when pursued.
* Database Layer: Lower post-rout rally thresholds in `_kv_rules` so units breaking under heavy casualties shatter permanently rather than repeatedly rallying; boost pursuit movement speed bonuses.
* Battle Lua Layer:
   * Poll all units every `0.5s` (with spatial grid/bounding-box pruning for performance).
   * Condition: `unit:is_routing() == true` AND at least one enemy unit is within `20m`.
   * Execution: Apply a hidden `rout_slaughter_debuff` `effect_bundle` setting melee defense/evasion and shield block chance to `0`, reducing armor mitigation by `50–75%`, and applying a `-10%` to `-15%` flee-speed penalty while closely pursued so pursuit attack animations connect reliably.

### Module 5: Retinue "Decapitation Shock" (`db/` + `script/battle/mod/`)

* Objective: Tie unit cohesion to each general's specific 6-unit retinue.
* Battle Lua Layer: Detect when a commanding general dies or shatters in battle, identify the specific units belonging to that general's retinue, and apply a 60-second Command Collapse `effect_bundle` cutting their melee defense, charge resistance, and morale in half to trigger localized flank collapses.

### Module 6: Lethal Fatigue (`db/`)

* Objective: Make stamina management decisive without over-punishing standard movement.
* Database Layer: Moderately increase fatigue accumulation from sprinting, melee combat, and proximity to fires (start around `1.3x–1.5x` rather than `2.0x`, tunable in `config.lua`), and steepen `Tired` / `Exhausted` penalties to melee evasion and movement speed.

## 3. Campaign & Logistics Modules (`db/` + `script/campaign/mod/`)

### Module 7: Scarce Supplies & Supply-Line Interdiction (`db/` + `script/campaign/mod/`)

* Objective: Enable operational maneuvering where cutting an enemy's road back to friendly territory starves them within 1–2 turns and forces decisive battles.
* Database Layer (`_kv_rules`): Reduce maximum army supply capacity from `100` to `45–50`, increase baseline hostile-territory drain to `15–20` per turn, and heighten attrition casualties + battle stamina/morale penalties at `0` supplies.
* Campaign Lua Layer (`script/campaign/mod/`): Hook `CharacterTurnStart` and `CharacterFinishedMovingEvent` to evaluate every active military force:
   1. Macro Encirclement (Region-Graph BFS): Run a Breadth-First Search across `region:adjacent_region_list()` from the army's current region to any region owned by its faction or a military ally. Treat enemy-controlled regions and regions containing enemy armies as blocked nodes. If no path exists, mark the army Encircled.
   2. Tactical Corridor Check: Locate the nearest friendly settlement coordinates (s_x, s_y) via `faction:region_list()`. Compute the shortest perpendicular distance from nearby enemy armies to the line segment connecting the army (a_x, a_y) and (s_x, s_y). If an enemy force sits within the Zone-of-Control corridor threshold while the army is outside immediate city proximity, mark its supply line Severed.
   3. Payload: Apply the `supply_line_severed` `effect_bundle` (`-30` supplies/turn for human players; `-18` supplies/turn for AI factions as a reaction buffer, plus `-15%` campaign movement range).

### Module 8: "Scorched Earth" Regional Devastation (`db/` + `script/campaign/mod/`)

* Objective: Make major battles and sacked cities leave multi-turn logistical dead zones.
* Campaign Lua Layer: Hook `BattleCompleted` and settlement loot/raze events. When total battle casualties exceed a configurable threshold (e.g., `3,000+` dead) or a settlement is sacked/razed, apply a 4-to-6-turn Devastated Land `effect_bundle` to the region: `-50%` replenishment, `-40%` food/income, and `+15` extra supply drain per turn for any army stationed in or marching through the region.

### Module 9: Brutal Seasonal Campaigning (`db/`)

* Objective: Make campaign seasons dictate operational tempo.
* Database Layer (`seasons_tables`, `effect_bundles_tables`): Increase winter supply drain and movement penalties across northern/central China; boost baseline battle flammability during dry late-summer and autumn turns.

### Module 10: Yellow Turban Fervor Guerrilla Logistics (`db/` + `script/campaign/mod/`)

* Objective: Allow Yellow Turban armies (`3k_main_subculture_yellow_turban` and `3k_dlc04_subculture_yellow_turban`) to live off sympathetic populations in hostile territory.
* Stepped Supply Offset Curve: Query regional Fervor (`pooled_resource_manager()`, key `3k_dlc04_fervor`) on `CharacterTurnStart` and `CharacterFinishedMovingEvent`, applying one of four mutually exclusive `effect_bundles`:
   * `Fervor 50–64`: Tier 1 (`+25%` hostile supply drain offset)
   * `Fervor 65–79`: Tier 2 (`+50%` hostile supply drain offset)
   * `Fervor 80–94`: Tier 3 (`+80%` hostile supply drain offset)
   * `Fervor 95–100`: Tier 4 (`+100%` hostile supply drain offset + minor local foraging)
   * Scorched Earth Override: If the region currently has Devastated Land active, cap the Fervor bundle at Tier 1.
* Virtual Supply Node Integration: Modify Module 7's Region-Graph BFS so that for Yellow Turban factions, any region with `Fervor >= 75` counts as a valid supply source (even if owned by an enemy), and bypass the corridor-blocking penalty whenever the army stands inside a `Fervor >= 75` region.

## 4. AI Safeguards & Asymmetric Guardrails (`db/` + Lua)

To prevent the Campaign AI (CAI) and Battle AI (BAI) from self-destructing under harsher logistics and lethality:

1. CAI Utility Weights (`cai_variables_tables`): Increase negative utility weights for seasonal attrition and low-supply regions, raise minimum supply thresholds before launching offensive tasks, and boost Yellow Turban subculture preference for high-Fervor regions.
2. Asymmetric Supply Drain Buffer: Apply softer supply-interdiction drain (`-18` vs. `-30`) to `not faction:is_human()` armies so CAI has a 1-turn reaction window to either attack the blocking army or retreat.
3. Campaign AI Winter & Fervor Guardrails (`FactionTurnStart`):
   * For AI armies in hostile territory during Winter with `supplies < 30` (not actively besieging a weak garrison), switch stance to Encampment or issue a scripted move order toward the nearest friendly settlement.
   * For AI Yellow Turban armies with `supplies < 35` in low-Fervor (`< 50`) hostile land, bias fallback movement toward the highest-Fervor adjacent region.
4. Battle AI General Preservation: Increase BAI commander self-preservation weights and add a Battle Lua check ordering AI generals to disengage toward their rear line when HP drops below `35%`.

## 5. Execution Instructions for Claude (Coding Agent)

1. Schema Discovery First: Inspect the unpacked local `db/` TSV schemas and `script/` Lua dumps to verify exact table names, foreign keys (`effect_bundles_tables`, `effect_bundles_to_effects_junctions_tables`, `_kv_rules`, `land_units_templates_tables`), and Lua API bindings (`battle_manager`, `cm:model()`, `pooled_resource_manager()`).
2. Scaffold Project Structure: Create a clean working directory separating `config/config.lua`, `db/` TSV overrides, `script/battle/mod/`, and `script/campaign/mod/`.
3. Implement Incrementally:
   * Step 1: Generate `config.lua` + DB overrides for Modules 1, 3, 6, and 9 (`1.5x` unit scale, lethality, fatigue, seasonal/supply `_kv_rules`).
   * Step 2: Implement `script/battle/mod/apocalyptic_battle.lua` (fire containment, rout pursuit slaughter, retinue decapitation shock, AI general retreat guardrail).
   * Step 3: Implement `script/campaign/mod/apocalyptic_campaign.lua` (Region-Graph BFS + corridor supply interdiction, Scorched Earth regional devastation, Yellow Turban Fervor tiers & virtual supply nodes, and AI winter/fervor guardrails).
   * Step 4: Provide exact RPFM import/packing instructions and custom-battle + campaign verification test steps.
