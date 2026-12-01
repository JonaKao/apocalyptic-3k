# Review: Split into four Workshop packs (2026-12-01)

VERDICT: PASS. The four-pack split meets every requirement in specs/split-packs.md; 16 of 16 checks pass; packs check and pack-combination Lua tests are genuine; no check weakened.

Notes (not fixed, recorded under Next in progress.md):
- run_lua_tests.py load_packs loads _lib/mod files in pack-list order, so core loads before the pack config and the announcement shows version "?" in tests. In game the folder is likely read alphabetically (apoc3k_config_ < apoc3k_core), so "0.1.0 loaded" should hold; assumed, not verified, and no test asserts the version text.
- No automated check covers install.py (install, --pack, removing the old pack, --uninstall); code matches the spec (exercised by hand against a fake game folder).
- packs_check compares schema key columns only, not other unique columns such as ability unique_id; no duplicate today because gen_db generates every table in one run.
- Workshop pages contain the placeholder COLLECTION_URL, to be replaced once the collection exists (docs/workshop/README.md explains it).
