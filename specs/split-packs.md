# Split into four Workshop mods (human request, 2026-12-01, verbatim)

Split apocalyptic-3k into four separate Steam Workshop mods that work alone and in any combination, replacing the single apocalyptic_3k.pack:

1. apoc3k_rout_command: rout slaughter, decapitation shock, AI general retreat (script/battle/mod/apoc3k_battle_rout.lua, apoc3k_battle_command.lua and their db tables)
2. apoc3k_fire: fire spread, damage and containment (apoc3k_battle_fire.lua, the fire/ground db tables)
3. apoc3k_battle_scale: unit scale, lethality, fatigue, spacing, reinforcement radius (db only: scale, lethality, fatigue, spacing tables and campaign_variables apoc3k_battle)
4. apoc3k_supply: supplies, supply lines, devastation, seasons, fervour and AI guardrails (all of script/campaign/mod and the supply, supply_line, devastation, fervour tables). Keep these together: fervour feeds the supply-line check and guardrails call apoc3k.supply.

Requirements:
- Packs must not collide. Two packs shipping a file at the same path means only one is loaded. Give each pack its own config (e.g. script/_lib/mod/apoc3k_config_<pack>.lua holding only its sections) and either a uniquely named core per pack, or a core that is byte-identical in every pack and guarded so loading it twice is harmless. No two packs may contain the same file path unless the content is identical, and no two packs may write rows with the same key to the same table.
- Entry points must only start modules that are present: a missing module is normal, not an error in the log. The battle entry point must work whether one, two or all three battle packs are installed, in any load order.
- config/config.lua stays the single source of truth for the numbers; the build splits it per pack.
- build.py builds all four packs into dist/ by default and one with --pack <name>. install.py installs all four (or --pack <name>), removes the old apocalyptic_3k.pack from the game's data folder, and --uninstall removes all of them.
- Workshop texts: replace docs/workshop.md with docs/workshop/<pack>.md for each pack (title, BBCode description, honest testing status, compatibility, link to the GitHub repo and to the collection) plus docs/workshop/collection.md with a title and description for a Steam collection "Apocalyptic Three Kingdoms". Testing status: rout/command and fire have been seen working in game, battle scale loads and works, supply has been unit-tested only and is an early version. Make tools/make_preview.ps1 produce one preview image per pack, visibly different from one another.
- Update README.md with the four mods, the recommended release order (1 to 4) and the collection.
- Checks: a check that builds all four packs, lists their contents and fails on any shared path with different content or any duplicate table key across packs; Lua tests that load every non-empty subset of the battle packs and of all packs, in both load orders, and confirm the right modules start and nothing errors; all existing tests still pass.
- docs/ingame-tests.md: add a short smoke test per pack and one for all four together, telling me which [apoc3k] lines to look for in lua_mod_log.txt.
