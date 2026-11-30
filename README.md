# apocalyptic-3k

Apocalyptic Three Kingdoms: a Total War: Three Kingdoms overhaul mod (.pack built with RPFM; db tables + Lua)

## What it does

An overhaul mod for Total War: Three Kingdoms that makes war brutal: bigger, deadlier
battles; fire that spreads fast and that idle troops can contain; routing units that get
cut down; armies that wobble when their general falls; scarce supplies and supply lines
that can be cut; regions left devastated by big battles and sacks; hard winters; and
Yellow Turban armies that live off high-Fervor land. AI guardrails keep the AI coping.

**Status:** all gameplay modules done and checked offline (F1-F10); install guide and
in-game test plan done (F11). Not yet tested in the game itself. The mod builds and loads, and changes battles: units 1.5x bigger
(about 240 infantry / 60 cavalry on Ultra), deadlier melee and missiles, heavier cavalry
charges, faster and harsher fatigue. Fire spreads faster over grass and scrub and hurts
troops; idle troops next to a burning building fight the fire and can put it out.
Routing units are cut down when pursued and rally less; a general's death breaks the
nerve of his own 6 units; wounded AI generals pull back. On the campaign map armies carry
at most 48 supplies, starve within about two turns in enemy land, suffer more attrition at
zero, and winters drain supplies faster and slow movement. An army whose road home is cut
(encircled, or an enemy army sitting on its line back) gets "Supply Line Severed": a much
faster drain and slower movement (milder for the AI). Battles with 3,000+ dead, captured
and razed cities leave the region "Devastated Land" for 4-6 turns (less food, income and
replenishment, extra supply drain). In Mandate of Heaven, Yellow Turban armies live off
high-fervour land (less supply drain, and 75+ fervour regions count as supply sources). AI
armies starving in hostile land in winter fall back toward friendly land or make camp, and
AI Yellow Turbans seek high-fervour regions. What the spec assumed versus what the game really has: `docs/schema-notes.md`. Scope: `specs/master-spec.md`; plan:
`features.json` (F1-F11).

## How to run

One-time setup (Windows, Python 3.12):

1. Download RPFM v5.3.3 for Windows from https://github.com/Frodo45127/rpfm/releases and
   unzip it into `tools/rpfm/bin/` (so `tools/rpfm/bin/rpfm_server.exe` exists).
2. `python3 -m pip install lupa`
3. `python3 tools/extract_vanilla.py` copies the game's tables and scripts into `vanilla/`
   (read only; takes a few minutes). Set `APOC3K_GAME_DIR` if the game is not in the
   default Steam folder.

Build and install:

```
python3 build.py        # regenerates db/ from config/config.lua, writes dist/apocalyptic_3k.pack
python3 install.py      # copies the pack into the game's data folder
```

Then start the game launcher, open **Mods**, tick **apocalyptic_3k** and press **Play**.
`python3 install.py --uninstall` removes it again. How to check it works in game:
`docs/ingame-tests.md`. To change balance, edit `config/config.lua` and rebuild.

### Install, play, remove (step by step)

1. Make sure the game has been started once through Steam, and that the setup above is done.
2. `python3 build.py` then `python3 install.py` (copies `apocalyptic_3k.pack` into
   `...\Total War THREE KINGDOMS\data\`).
3. Start Total War: THREE KINGDOMS from Steam. In the launcher click **Mods**, tick
   **apocalyptic_3k**, then **Play**. Start a **new** campaign (the supply and AI rules work best
   from turn 1; old saves may behave oddly).
4. To check it is running and to test each feature, follow `docs/ingame-tests.md`.
5. To remove it: untick it in the launcher's Mods tab, or `python3 install.py --uninstall`.
   Campaigns saved with the mod should be continued with the mod.

### Manual packing with RPFM (without build.py)

If the Python build does not work, the pack can be made by hand in RPFM's window:

1. Run `python3 tools/gen_db.py` once, so `db/` holds the generated tables.
2. Start `tools\rpfm\bin\rpfm_ui.exe`, choose **Total War: Three Kingdoms** as the game
   (Game Selected menu), then **PackFile > New PackFile**.
3. Right-click the new pack > **Add > Add Folder**: add this project's `db` folder and its
   `script` folder (keep the folder names, so files end up under `db/...` and `script/...`).
   RPFM imports the `.tsv` files as tables.
4. Add `config/config.lua` and rename it in the pack to
   `script/_lib/mod/apoc3k_config.lua`.
5. **PackFile > Save PackFile As...** `apocalyptic_3k.pack`, set the pack type to **Mod**, and
   copy it into the game's `data` folder.

### Publishing on the Steam Workshop

The upload uses your own Steam account, so it is done by hand in the game's launcher.
`docs/workshop.md` has the title and the page description (BBCode).
`powershell -ExecutionPolicy Bypass -File tools/make_preview.ps1` draws the preview image
`dist/apocalyptic_3k.png`. The launcher expects it next to the pack in the game's `data\`
folder, with the same name as the pack.

## How it is built

- `config/config.lua`: every tuning number, in one place. Packed as
  `script/_lib/mod/apoc3k_config.lua` and also read by `tools/gen_db.py`
- `script/_lib/mod/apoc3k_core.lua`: shared logger (`lua_mod_log.txt`), pcall-wrapped
  listeners and timers, config access; loaded in battle and campaign
- `script/battle/mod/apocalyptic_battle.lua`: battle entry point; starts the modules
  (`apoc3k_battle_common.lua` helpers, `apoc3k_battle_fire.lua` fire scan,
  `apoc3k_battle_rout.lua` pursuit scan, `apoc3k_battle_command.lua` retinues + AI generals)
- `tools/dbgen/abilities.py`: hidden unit abilities, the battle stand-in for effect bundles
  (3K battle scripts cannot apply effect bundles)
- `script/campaign/mod/apocalyptic_campaign.lua`: campaign entry point (listeners);
  `apoc3k_campaign_common.lua` helpers, `apoc3k_campaign_supply.lua` supply-line checks,
  `apoc3k_campaign_devastation.lua` Scorched Earth, `apoc3k_campaign_fervour.lua` Yellow Turbans,
  `apoc3k_campaign_guardrails.lua` AI fallbacks
- `tools/gen_db.py` + `tools/dbgen/*.py`: write `db/` (never edit `db/` by hand);
  `dbgen/battle.py` = unit scale, spacing, lethality, cavalry, fatigue; `fire.py`, `rout.py`;
  `campaign.py` = supplies, winter, attrition; `supply_line.py`, `devastation.py`, `fervour.py`
- `build.py`: generates `db/`, then packs everything into `dist/apocalyptic_3k.pack` with RPFM
- `install.py`: copies the pack into the game (only that one file)
- `tests/`: offline Lua tests against a mock game API (`tests/run_lua_tests.py`) and tool tests
- `tools/rpfm_client.py`: talks to the RPFM server (RPFM 5 has no command-line tool)
- `tools/extract_vanilla.py`: copies vanilla tables, scripts and API names into `vanilla/`
- `docs/schema-notes.md`: every table, event and API name the mod relies on, checked

## How it is checked

<!-- aaf:checks:start -->
Every change must pass these before it is committed:

- **Spec coverage and asset rules**: `python3 checks/spec_coverage.py`
- **F1 toolchain and verified spec names**: `python3 checks/f01_schema.py`
- **Lua compile and script rules**: `python3 checks/lua_lint.py`
- **Build tool tests (validator, generator)**: `python3 -m unittest discover -s tests/py -q`
- **Lua unit tests (mock game API)**: `python3 tests/run_lua_tests.py`
- **DB overrides valid against 3K schema**: `python3 checks/validate_db.py`
- **F3 battle DB = vanilla x config**: `python3 tools/gen_db.py && python3 checks/f03_battle_db.py`
- **F4 fire DB + hidden abilities**: `python3 tools/gen_db.py && python3 checks/f04_fire_db.py`
- **F5 rout + command DB**: `python3 tools/gen_db.py && python3 checks/f05_rout_db.py`
- **F6 campaign DB (supplies, winter, attrition)**: `python3 tools/gen_db.py && python3 checks/f06_campaign_db.py`
- **F7 supply-line bundles**: `python3 tools/gen_db.py && python3 checks/f07_supply_line_db.py`
- **F8 devastation bundle**: `python3 tools/gen_db.py && python3 checks/f08_devastation_db.py`
- **F9 fervour tier bundles**: `python3 tools/gen_db.py && python3 checks/f09_fervour_db.py`
- **F11 install guide and test plan**: `python3 checks/f11_docs.py`
- **Build pack and verify contents**: `python3 checks/build_check.py`
<!-- aaf:checks:end -->

## History

Finished tasks, newest first. Generated from the project's records on every commit.

<!-- aaf:history:start -->
- 2026-11-30: F11: Packing, install guide and in-game test plan (spec 5.4) (review passed, a follow-up fix is waiting for a decision)
- 2026-11-30: F10: AI winter and fervour guardrails (AI-3) (review passed)
- 2026-11-30: F9: Yellow Turban Fervor logistics (Module 10) (review passed)
- 2026-11-30: F8 follow-up: review the devastation shortening fix (review passed)
- 2026-11-30: F8: Scorched Earth regional devastation (Module 8) (2 attempts, review passed, a follow-up fix is waiting for a decision)
- 2026-11-30: F7: Supply-line interdiction script (Module 7, AI-2) (2 attempts, review passed)
- 2026-11-30: F6: Campaign DB: supplies, seasons, CAI weights (Modules 7-db, 9, AI-1) (2 attempts, review passed)
- 2026-11-28: F5: Rout slaughter, decapitation shock, AI general retreat (Modules 4, 5, AI-4) (review passed)
- 2026-11-28: F4: Fire DB tuning and battle containment script (Module 2) (2 attempts, review passed)
- 2026-11-28: F3: Battle DB: scale, lethality, fatigue (Modules 1, 3, 6) (review passed)
- 2026-11-28: F2: Scaffold, config.lua and build pipeline (2 attempts, review passed)
- 2026-11-28: F1: Toolchain and schema discovery (3 attempts, review passed)
<!-- aaf:history:end -->
