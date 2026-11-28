# Review F2 (iteration 2): PASS

- [minor] checks/lua_lint.py RAW_CALLS only matches literal `bm:`; `get_bm():repeat_callback(...)` bypasses the pcall rule.
- [note] number rule cuts at first `--` before stripping strings ("--" inside a string hides later numbers).
- [note] no config key for battle reinforcement timers (dropped by decision; revisit in F3).
- [note] README checks block regenerates on commit.
- [note] rpfm_client sessions wait for the 5-minute timeout (documented).
All 7 checks pass; lint/validator negative probes behave.
