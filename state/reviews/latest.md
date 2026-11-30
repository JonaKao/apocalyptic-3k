# Review F9 (iteration 1): PASS

Notes only:
- At sea the last tier bundle stays on the force (likely display only; hostile effect has a regionless variant).
- drain_base is fixed; raising supply.hostile_drain_mult would shrink the offsets' share.
- Any pcall failure in V.value is logged as "not available in this campaign" (could hide other failures).
- No test for a remote 75+ region reached through lower regions (code path covered by S.is_source).
- Fervour in other campaigns: open question for the human.
5 mutants all caught; 14/14 checks pass.
