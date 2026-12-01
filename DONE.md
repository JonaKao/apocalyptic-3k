# Definition of done: apocalyptic-3k

A task is finished only when every item below holds. The reviewer checks each one.

## Always

- [ ] Every check in `project.json` passes (`python3 framework/aaf.py check apocalyptic-3k`)
- [ ] No check, test or threshold was weakened, skipped or removed to get there
- [ ] The task's own success is covered by a check, not only by manual inspection
- [ ] The reviewer subagent returned PASS
- [ ] `state/progress.md` says what changed and what is next
- [ ] `README.md` describes the project as it is now, including this change
- [ ] Plots produced by the task were opened and inspected; irregularities are noted

## Project-specific

- [ ] Every table, column, Lua event and API call the change uses is confirmed in the
      extracted vanilla data or CA's Lua and listed in `docs/schema-notes.md`
- [ ] Any deviation from `specs/master-spec.md` is recorded with `aaf.py decide`
- [ ] No tuning number is hard-coded outside `config/config.lua`
- [ ] All Lua compiles as Lua 5.1, and every recurring callback is `pcall`-wrapped and logs
      to `lua_mod_log.txt`
- [ ] Every DB override row validates against the RPFM 3K schema; every foreign key
      (effect, bundle, unit, scope) resolves to a vanilla or mod key
- [ ] New DB keys start with `apoc3k_`; no vanilla file or pack is modified
- [ ] `python3 build.py` produces the four `dist/<pack>.pack` files containing the changed files, and they combine without conflicts (`checks/packs_check.py`)
- [ ] Lua logic for the feature has offline unit tests against the mock game API, covering
      the spec's thresholds and edge cases (e.g. melee lockout, tier boundaries 49/50/64/65,
      human vs AI drain, BFS blocked/unblocked)
- [ ] `docs/ingame-tests.md` has numbered, beginner-friendly steps to verify the feature in
      the game, with what to look for and what to read in `lua_mod_log.txt`

## When stuck, report

- What you tried, in order, and why each attempt failed
- The failing check output (shortened)
- The one decision or piece of information you need from the human
