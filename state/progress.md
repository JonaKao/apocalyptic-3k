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

- F2: scaffold, `config/config.lua`, logger/pcall helper, lupa mock API test harness,
  `tools/gen_db.py`, `build.py`, `install.py`, checks.

- Reviewer notes from F1: in F6 find a mechanism for Module 9 winter movement penalties and
  dry-season battle flammability (season_attritions_tables, battle_weather_types_tables,
  campaign_ground_types_climate_overrides_tables); give spec bundle names the apoc3k_ prefix;
  rows proven only by exe strings are not proof of binding.

## Questions for the human (collected for the run report)

- Re-enable Fervour outside Mandate of Heaven, so Module 10 works in the 190 campaign?
- OK that the agent read `Three_Kingdoms.exe` (read-only) for API names?

## Known issues

- Engine bindings taken from exe strings (e.g. `change_on_fire`, `walk_to`,
  `change_stance`, `CharacterFinishedMovingEvent`) are unverified until tested in game.
