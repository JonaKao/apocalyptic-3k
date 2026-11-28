# apocalyptic-3k

Apocalyptic Three Kingdoms: a Total War: Three Kingdoms overhaul mod (.pack built with RPFM; db tables + Lua)

## What it does

An overhaul mod for Total War: Three Kingdoms that makes war brutal: bigger, deadlier
battles; fire that spreads fast and that idle troops can contain; routing units that get
cut down; armies that wobble when their general falls; scarce supplies and supply lines
that can be cut; regions left devastated by big battles and sacks; hard winters; and
Yellow Turban armies that live off high-Fervor land. AI guardrails keep the AI coping.

**Status:** toolchain ready and the game's data verified (F1); the mod itself is not
built yet. What the spec assumed versus what the game really has: `docs/schema-notes.md`. Scope: `specs/master-spec.md`; plan:
`features.json` (F1-F11).

## How to run

One-time setup (Windows, Python 3.12):

1. Download RPFM v5.3.3 for Windows from https://github.com/Frodo45127/rpfm/releases and
   unzip it into `tools/rpfm/bin/` (so `tools/rpfm/bin/rpfm_server.exe` exists).
2. `python3 -m pip install lupa`
3. `python3 tools/extract_vanilla.py` copies the game's tables and scripts into `vanilla/`
   (read only; takes a few minutes). Set `APOC3K_GAME_DIR` if the game is not in the
   default Steam folder.

The mod is not built yet. When it is: `python3 build.py`, then `python3 install.py`, then
enable *apocalyptic_3k* in the game launcher's Mods tab.

## How it is built

- `config/config.lua`: every tuning number, in one place
- `db/`: database table overrides (TSV), generated from vanilla data x config
- `script/battle/mod/`, `script/campaign/mod/`: the Lua game logic
- `build.py`: packs everything into `dist/apocalyptic_3k.pack` with RPFM
- `tools/rpfm_client.py`: talks to the RPFM server (RPFM 5 has no command-line tool)
- `tools/extract_vanilla.py`: copies vanilla tables, scripts and API names into `vanilla/`
- `docs/schema-notes.md`: every table, event and API name the mod relies on, checked

## How it is checked

<!-- aaf:checks:start -->
Every change must pass these before it is committed:

- **Spec coverage and asset rules**: `python3 checks/spec_coverage.py`
- **F1 toolchain and verified spec names**: `python3 checks/f01_schema.py`
<!-- aaf:checks:end -->

## History

Finished tasks, newest first. Generated from the project's records on every commit.

<!-- aaf:history:start -->
- 2026-11-28: F1: Toolchain and schema discovery (3 attempts, review passed)
<!-- aaf:history:end -->
