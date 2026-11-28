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

- F3: battle DB generators (scale, lethality, fatigue) in `tools/dbgen/`.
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

## Questions for the human (collected for the run report)

- Re-enable Fervour outside Mandate of Heaven, so Module 10 works in the 190 campaign?
- OK that the agent read `Three_Kingdoms.exe` (read-only) for API names?

## Known issues

- Engine bindings taken from exe strings (e.g. `change_on_fire`, `walk_to`,
  `change_stance`, `CharacterFinishedMovingEvent`) are unverified until tested in game.
