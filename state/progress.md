# Progress

## Current state

- **F1 done (toolchain + schema discovery).** RPFM v5.3.3 in `tools/rpfm/bin/` (no CLI in
  RPFM 5; scripted through `rpfm_server.exe` with `tools/rpfm_client.py`), lupa (Lua 5.1)
  installed. `tools/extract_vanilla.py` fills `vanilla/` with 1,503 DB tables (TSV),
  1,454 CA scripts and the exe's identifier strings. `docs/schema-notes.md` lists every
  spec name with what the game really has; `checks/f01_schema.py` re-verifies them
  (tables, columns, kv keys, DB keys, events, API names).
- Probe confirmed: `files.add_from_disk` with `.tsv` files under `db/<table>/` creates real
  DB tables in a new pack and `pack.save` writes a Mod pack, so F2's build is straightforward.

- **F2 (scaffold + build).** `config/config.lua` (all spec constants), shared core
  `script/_lib/mod/apoc3k_core.lua`, lupa mock harness (`tests/run_lua_tests.py`,
  `tests/mock/mock_game.lua`), `tools/gen_db.py` (+ `tools/dbgen/` generator modules),
  `checks/validate_db.py` against `vanilla/schema/` (1,501 table definitions dumped by
  `extract_vanilla.py --schema`), `build.py` (RPFM pack) and `install.py`. Checks: Lua
  compile + rules, Lua tests, tool tests, DB validation, build + pack contents.

- **F3 (battle DB).** `tools/dbgen/battle.py` writes 11 tables (1,288 rows): unit counts x
  scale profile (+hp), spacing, campaign reinforcement radius, melee/AP damage, melee
  defence, shields, projectiles, casualty morale, mount mass/charge speed, cavalry charge
  bonus, fatigue rates and Tired/Exhausted penalties. `checks/f03_battle_db.py` recomputes all
  of it independently and guards the army structure tables.

- **F4 (fire).** `tools/dbgen/fire.py`: faster/longer fire spread, easier ignition, fire
  damages troops, grass/scrub/wood ignite; hidden abilities `apoc3k_ability_fire_containment`
  and `apoc3k_ability_fire_shock` on every land unit (`tools/dbgen/abilities.py`, from CA's
  heavenly_grace rows). Battle Lua: `apoc3k_battle_common.lua` (unit index, per-unit
  controllers, ability trigger), `apoc3k_battle_fire.lua` (1 s scan, shock, containment,
  extinguish), `apocalyptic_battle.lua` (start at load). 17 Lua fire tests.
  Limit: only burning buildings are visible to scripts (ground fire is DB-only). Ground
  fire morale/fatigue via the engine's 3k_main_vegetation_fire_spread phase. Hidden
  abilities set every behaviour column explicitly (template rooted units). Battle modules
  start on the first tick, independent of file load order.
- F4 notes for in-game testing: ability re-trigger cadence may flicker; unit controllers
  on every unit (release_control each scan) may affect AI armies; bm:callback(0) timing.
- F5 facts: generals are `unit:unit_class() == "com"` (CA advice scripts); player side is
  `bm:local_alliance()`; melee defence x0 and scalar_bracing are vanilla ability stat forms.

- **F5 (routs, generals).** `tools/dbgen/rout.py`: shatter sooner (2 routs, 25%/35%
  casualty thresholds), pursuit charge bonus x1.5, hidden abilities rout_slaughter and
  command_collapse (60 s). Lua: `apoc3k_battle_rout.lua` (0.5 s scan, spatial grid),
  `apoc3k_battle_command.lua` (retinue map by unit order, collapse on general death or
  shatter, AI general retreat below 35% hp). 23 more Lua tests.

- **F6 (campaign DB).** `tools/dbgen/campaign.py`: supply max 48 / start 40 / low 15,
  winter drain x1.6 + -20% movement (winter bundles), 0-supply attrition 20% -> 30% per turn
  (the 5% 'attrition_morale' row is referenced by no vanilla attrition, likely inert), empty
  supplies -> battle fatigue level 3 and morale -12 (vanilla -8 x1.5). Dry-season fire and CAI weights have no
  lever (decisions); hostile drain left vanilla (already starves in 2 turns at 48).

- **F7 (supply lines).** `tools/dbgen/supply_line.py` (human -30 / AI -18 bundles, -15%
  movement). Campaign Lua: `apoc3k_campaign_common.lua`, `apoc3k_campaign_supply.lua` (region
  BFS, corridor, payload, hooks for F9), `apocalyptic_campaign.lua` (listeners on first tick).
  Campaign mock `tests/mock/mock_campaign.lua`; 21 Lua tests. Corridor check also in
  friendly land (only city proximity exempts); bundle removed at sea.

- **F8 (Scorched Earth).** `tools/dbgen/devastation.py` (region bundle: supply -15 for any army,
  replenishment -50%, food -40%, income -40%). `apoc3k_campaign_devastation.lua`: men counted
  on PendingBattle / BattleCompleted, 3000+ dead -> 4-6 turns; capture (switchable) 4, raze 6.
  12 Lua tests.

- **F9 (Yellow Turbans).** `tools/dbgen/fervour.py` (4 tier bundles, offset x 30 drain, tier 4
  +3 forage). `apoc3k_campaign_fervour.lua`: one tier from regional fervour, cap 1 in
  Devastated Land, virtual supply nodes and corridor bypass at 75+ via supply hooks. Inactive
  outside Mandate of Heaven. 13 Lua tests.

- **F10 (AI guardrails).** `apoc3k_campaign_guardrails.lua` on FactionTurnStart (AI only):
  winter <30 supplies in hostile land -> walk to nearest friendly settlement or camp (not when
  besieging a weak garrison); YT <35 in <50 fervour -> highest-fervour neighbour. walk_to /
  change_stance unverified, pcall'ed. 13 Lua tests.

- **F11 (guide + test plan).** README: step-by-step install/play/remove and manual RPFM
  packing; `docs/ingame-tests.md`: order, time estimate, module table, 9 sections;
  `checks/f11_docs.py` verifies coverage and that every quoted log line exists in the scripts.
  Final pack built (54 files, 41 tables) and installed into the game's data folder
  (2026-11-30). Waiting for the human's in-game test results.

## Key findings that shape later features

- Army supplies = military force morale (`campaign_variables_tables.military_force_morale_*`).
- Fervour: real key `3k_dlc04_pooled_resource_fervour_regional`, active only in Mandate of
  Heaven; only one YT subculture (`3k_main_subculture_yellow_turban`).
- Unit counts: vanilla Ultra baseline 160 infantry / 80 cavalry; scale multiplies these.
- Battle: no effect-bundle API; use hidden abilities + unitcontroller calls (in-game test).
- Campaign: `cm:query_model()` / `cm:modify_model()` (not `cm:model()`); casualties via
  `CampaignBattleLoggedEvent`; sack via `GarrisonOccupiedEvent`; raze via `SettlementRazed`.
- No supply/attrition CAI variables; AI-1 leans on the Lua guardrails.
- F6: scale all hostile-drain bundle variants (difficulty, `_kong_rong`, `_yellow_turban`, bandits).

## Next

- Human: run `docs/ingame-tests.md` and report results; F11 passes once they are recorded.
- F10 notes: garrison size read via garrison forces' general region (unverified: may make every
  siege look weak); a missing change_stance logs per army per turn.
- F9 notes: tier bundle stays at sea; drain_base does not follow supply.hostile_drain_mult;
  V.value logs any failure as "not available in this campaign".
- F7 in-game: tune interdiction distances (campaign coordinate scale unknown); a stationary
  army is re-checked only on its own turn start/move (one-turn delay); rebel armies may not
  count as "at war" and so may not block lines; watch end-turn time (O(armies^2)).
- F5 notes for in-game testing: retinue mapping by unit order is the biggest risk (check
  the logged mapping); reinforcement armies arriving mid-battle are not mapped; rout
  slaughter re-trigger cadence and abilities on routing units are unverified.
- In-game: run `docs/ingame-tests.md` section 0 (mod loads) when convenient.

- Reviewer notes from F1: in F6 find a mechanism for Module 9 winter movement penalties and
  dry-season battle flammability (season_attritions_tables, battle_weather_types_tables,
  campaign_ground_types_climate_overrides_tables); give spec bundle names the apoc3k_ prefix;
  rows proven only by exe strings are not proof of binding.

- Lint notes (F2 reviews, not defects yet): other registration forms
  (register_phase_change_callback, add_first_tick_callback, core["add_listener"], stored
  method references) are not caught; a short string containing "[[" can hide code from the
  number rule. Battle reinforcement timers have no config key (dropped by decision).
- F3 data facts: DB cavalry units have 40 riders (not 80 as F1 notes first said), infantry 160;
  spacing lives in unit_spacings_tables; horse mass on mounts_tables.entity battle entities.

## Four Workshop packs (2026-12-01, specs/split-packs.md)

The mod now ships as four packs instead of apocalyptic_3k.pack: apoc3k_rout_command,
apoc3k_fire, apoc3k_battle_scale (DB only), apoc3k_supply. Membership in tools/packs.py
(db files by stem); shared scripts (core, battle common, battle entry) ship byte-identical;
each script pack has a generated apoc3k_config_<pack>.lua that deep-merges into
APOC3K_CONFIG and registers the pack. Entry points start only installed modules (missing =
trace, not error) and log `packs enabled: ...`. build.py/install.py per pack (install
removes the old pack). checks/packs_check.py: shared paths identical, no DB key in two
packs, each pack's DB validates alone, config coverage. tests/lua/test_packs.lua: all
subsets x both orders (76 tests). Workshop texts docs/workshop/, previews per pack.
Next: the human re-runs smoke tests 0a-0e (docs/ingame-tests.md) after `python3 install.py`;
collection URL goes into the pages after the first upload (COLLECTION_URL).
Review notes (split): tests load core before the pack config (version "?" in tests; in game
the alphabetical order should give "0.1.0", unverified, smoke test 0a shows it); install.py
has no automated check (hand-tested against a fake game folder); packs_check checks schema
keys only, not ability unique_id (safe while gen_db generates all tables in one run).

## In-game test results (human)

- 2026-11-30, section 0 + first custom battle: the mod loads (battle load line, all four
  battle files loaded, `battle modules started`). Unit sizes 180 infantry / 46 cavalry at
  the human's **Large** unit-size setting (vanilla 120 there): Large is 0.75x Ultra, so
  240 / 60 at Ultra; scaling works. Fire spread felt more intense. Retinue map logged
  15 generals, 87 units. Finding: `on_fire` is not bound on battle buildings, so fire
  containment was inactive; fixed to probe `on_fire`, `burning`, `IsOnFire` and log the
  building's real methods if none works. Campaign side not tested yet.
- 2026-12-02, all four packs, Historical Battle: the game crashed natively ~1 s after
  `battle modules started: fire, rout, command` (no fire-scan log line followed). Most
  likely cause: the fire scan calling the unverified names `burning` / `IsOnFire` on
  building objects. Fixed: engine names on buildings are only called if the building's
  metatable lists them. Re-test: docs/ingame-tests.md section 2 step 8.

## Questions for the human (answered 2026-11-30)

- Fervour outside Mandate of Heaven: no, Mandate only.
- Reading `Three_Kingdoms.exe` read-only: approved.
- Devastation on every capture (`devastation.sack_on_capture`): keep.
- Formation spacing (`scale.spacing_mult = 0.9`): keep.
All four match the built mod; no config change. Remaining: the human's in-game test (F11).

## Known issues

- Engine bindings taken from exe strings (e.g. `change_on_fire`, `walk_to`,
  `change_stance`, `CharacterFinishedMovingEvent`) are unverified until tested in game.
