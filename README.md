# apocalyptic-3k

Apocalyptic Three Kingdoms: a Total War: Three Kingdoms overhaul, shipped as four Steam
Workshop mods (.pack files built with RPFM; db tables + Lua) that work alone or together.

## What it does

An overhaul for Total War: Three Kingdoms that makes war brutal: bigger, deadlier battles;
fire that spreads fast and that idle troops can contain; routing units that get cut down;
armies that wobble when their general falls; scarce supplies and supply lines that can be
cut; regions left devastated by big battles and sacks; hard winters; and Yellow Turban
armies that live off high-Fervor land. AI guardrails keep the AI coping.

### The four mods

Each is its own pack and Workshop item. Any combination works, in any load order.

| # | Pack | Workshop title | What it does | Tested |
|---|---|---|---|---|
| 1 | `apoc3k_rout_command` | Rout Slaughter & Command Collapse | pursued routers are cut down and shatter sooner; a fallen general breaks his 6 units; wounded AI generals pull back | seen working in game |
| 2 | `apoc3k_fire` | Devastating Fire | faster, fiercer fire over grass, scrub and buildings; idle troops next to a burning building put it out | seen working in game |
| 3 | `apoc3k_battle_scale` | Massive & Lethal Battles | 1.5x units (240 infantry / 60 cavalry on Ultra), deadlier melee, missiles and charges, harsher fatigue, wider reinforcement radius (DB only) | loads and works in game |
| 4 | `apoc3k_supply` | Supply, Scorched Earth & Seasons | 48 max supplies, cuttable supply lines ("Supply Line Severed"), "Devastated Land" after 3,000+ dead or captures/razing, harsh winters, Yellow Turban fervour (Mandate of Heaven), AI winter fallbacks | unit-tested only (early version) |

**Release order:** 1 to 4, the best-tested first. Pack 4 needs a new campaign; the battle
packs can be added to a running one.

**Collection:** the four are grouped in the Steam collection "Apocalyptic Three Kingdoms"
(`docs/workshop/collection.md`).

**Status:** all gameplay modules done and checked offline (F1-F10); install guide and in-game
test plan done (F11). In game so far: the battle packs load, units are 1.5x larger, fire is
fiercer, routs and command collapse work; campaign side not yet played. What the spec assumed
versus what the game really has: `docs/schema-notes.md`. Scope: `specs/master-spec.md` and
`specs/split-packs.md`; plan: `features.json` (F1-F11).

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
python3 build.py                     # regenerates db/ from config/config.lua, writes dist/<pack>.pack x4
python3 build.py --pack apoc3k_fire  # just one pack
python3 install.py                   # copies all four into the game's data folder
python3 install.py --pack apoc3k_fire
```

`install.py` also removes the old single `apocalyptic_3k.pack` (it would collide with the
four). Then start the game launcher, open **Mods**, tick the `apoc3k_` packs you want and
press **Play**. `python3 install.py --uninstall` removes them all again (`--pack` for one).
How to check it works in game: `docs/ingame-tests.md`. To change balance, edit
`config/config.lua` and rebuild.

### Install, play, remove (step by step)

1. Make sure the game has been started once through Steam, and that the setup above is done.
2. Close the game. `python3 build.py` then `python3 install.py` (copies the four packs into
   `...\Total War THREE KINGDOMS\data\`).
3. Start Total War: THREE KINGDOMS from Steam. In the launcher click **Mods**, tick the
   `apoc3k_` packs you want, then **Play**. With `apoc3k_supply`, start a **new** campaign
   (the supply and AI rules work best from turn 1; old saves may behave oddly).
4. To check it is running and to test each feature, follow `docs/ingame-tests.md`
   (section 0 has a 5-minute smoke test per pack).
5. To remove: untick in the launcher's Mods tab, or `python3 install.py --uninstall`.
   Campaigns saved with `apoc3k_supply` should be continued with it.

### Manual packing with RPFM (without build.py)

If the Python build does not work, a pack can be made by hand in RPFM's window. `python3
tools/packs.py` prints exactly which files go into which pack.

1. Run `python3 tools/gen_db.py` once, so `db/` holds the generated tables.
2. Run `python3 -c "import sys; sys.path.insert(0, 'tools'); import packs, pathlib;
   packs.stage('apoc3k_fire', pathlib.Path('dist/stage/apoc3k_fire'))"` (with the pack
   name you want): it writes that pack's files, generated config included, to
   `dist/stage/<pack>/`.
3. Start `tools\rpfm\bin\rpfm_ui.exe`, choose **Total War: Three Kingdoms** as the game
   (Game Selected menu), then **PackFile > New PackFile**.
4. Right-click the new pack > **Add > Add Folder**: add the `db` and `script` folders from
   `dist/stage/<pack>/` (keep the folder names, so files end up under `db/...` and
   `script/...`). RPFM imports the `.tsv` files as tables.
5. **PackFile > Save PackFile As...** `<pack>.pack`, set the pack type to **Mod**, and copy it
   into the game's `data` folder.

### Publishing on the Steam Workshop

The upload uses your own Steam account, so it is done by hand in the game's launcher, one
pack at a time in the release order above. `docs/workshop/` has, per pack, the title and
the page description (BBCode), plus the collection's text; `docs/workshop/README.md` says
how they fit together. `powershell -ExecutionPolicy Bypass -File tools/make_preview.ps1`
draws one preview image per pack, `dist/<pack>.png`. The launcher expects each next to its
pack in the game's `data\` folder, with the same name as the pack. After the first upload,
create the collection and put its URL into the pages (`COLLECTION_URL`).

## How it is built

- `config/config.lua`: every tuning number, in one place; read by `tools/gen_db.py`, and
  split per pack by `build.py` into `script/_lib/mod/apoc3k_config_<pack>.lua` (only that
  pack's sections; the files merge into one config when several packs are enabled)
- `tools/packs.py`: which db files and scripts go into which pack (db files by name), the
  config split, and staging; files shared by several packs ship byte-identical
- `script/_lib/mod/apoc3k_core.lua`: shared logger (`lua_mod_log.txt`), pcall-wrapped
  listeners and timers, config access; in every script pack, loaded in battle and campaign
- `script/battle/mod/apocalyptic_battle.lua`: battle entry point (in packs 1 and 2); starts
  the modules that are installed (`apoc3k_battle_common.lua` helpers,
  `apoc3k_battle_fire.lua` fire scan, `apoc3k_battle_rout.lua` pursuit scan,
  `apoc3k_battle_command.lua` retinues + AI generals)
- `tools/dbgen/abilities.py`: hidden unit abilities, the battle stand-in for effect bundles
  (3K battle scripts cannot apply effect bundles)
- `script/campaign/mod/apocalyptic_campaign.lua`: campaign entry point (listeners, pack 4);
  `apoc3k_campaign_common.lua` helpers, `apoc3k_campaign_supply.lua` supply-line checks,
  `apoc3k_campaign_devastation.lua` Scorched Earth, `apoc3k_campaign_fervour.lua` Yellow Turbans,
  `apoc3k_campaign_guardrails.lua` AI fallbacks
- `tools/gen_db.py` + `tools/dbgen/*.py`: write `db/` (never edit `db/` by hand);
  `dbgen/battle.py` = unit scale, spacing, lethality, cavalry, fatigue; `fire.py`, `rout.py`;
  `campaign.py` = supplies, winter, attrition; `supply_line.py`, `devastation.py`, `fervour.py`
- `build.py`: generates `db/`, then builds `dist/<pack>.pack` for each pack with RPFM
- `install.py`: copies the packs into the game (only the mod's own pack files)
- `tools/make_preview.ps1`: Workshop preview images; `docs/workshop/`: Workshop texts
- `tests/`: offline Lua tests against a mock game API (`tests/run_lua_tests.py`, including
  every combination of packs in both load orders) and tool tests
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
- **Build the four packs and verify contents**: `python3 checks/build_check.py`
- **Packs combine: no shared path or DB key conflicts**: `python3 checks/packs_check.py`
<!-- aaf:checks:end -->

## History

Finished tasks, newest first. Generated from the project's records on every commit.

<!-- aaf:history:start -->
- 2026-12-01: Split into four Workshop packs (specs/split-packs.md) (first try, review passed)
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
