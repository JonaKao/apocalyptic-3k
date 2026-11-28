# Review F5 (iteration 1): PASS

Notes only:
- Retinue mapping assumes generals are followed by their units in army order (biggest in-game risk; in-game test step 4).
- Reinforcement armies arriving later are not mapped.
- Release test does not observe release_control / B.held clearing.
- Rout slaughter re-trigger cadence unverified (same as F4).
- stat_missile_block_chance lacked its own schema row.
- Rally thresholds live in _kv_morale_tables, not the spec's _kv_rules (documented, no decision).
- grid_cell >= pursuit_radius only enforced by a test.
All 10 checks pass.
