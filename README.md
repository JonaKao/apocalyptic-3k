# apocalyptic-3k

Apocalyptic Three Kingdoms: a Total War: Three Kingdoms overhaul mod (.pack built with RPFM; db tables + Lua)

## What it does

An overhaul mod for Total War: Three Kingdoms that makes war brutal: bigger, deadlier
battles; fire that spreads fast and that idle troops can contain; routing units that get
cut down; armies that wobble when their general falls; scarce supplies and supply lines
that can be cut; regions left devastated by big battles and sacks; hard winters; and
Yellow Turban armies that live off high-Fervor land. AI guardrails keep the AI coping.

**Status:** project set up; nothing built yet. Scope: `specs/master-spec.md`; plan:
`features.json` (F1-F11).

## How to run

Not built yet. When it is: `python3 build.py`, then `python3 install.py`, then
enable *apocalyptic_3k* in the game launcher's Mods tab.

## How it is built

- `config/config.lua`: every tuning number, in one place
- `db/`: database table overrides (TSV), generated from vanilla data x config
- `script/battle/mod/`, `script/campaign/mod/`: the Lua game logic
- `build.py`: packs everything into `dist/apocalyptic_3k.pack` with RPFM

## How it is checked

<!-- aaf:checks:start -->
Every change must pass these before it is committed:

- **Spec coverage and asset rules**: `python3 checks/spec_coverage.py`
<!-- aaf:checks:end -->

## History

Finished tasks, newest first. Generated from the project's records on every commit.

<!-- aaf:history:start -->
_No finished tasks yet._
<!-- aaf:history:end -->
