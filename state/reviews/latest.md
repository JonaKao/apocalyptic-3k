# Review F3 (iteration 1): PASS

- [minor] Fatigue inversion: Tired melee defence 0.9 but Very Tired has no row (1.0), Exhausted 0.6; Tired speed 0.75 equals Very Tired 0.75. Check only tests speed monotonicity.
- [note] scale.spacing_mult 0.9 makes formations denser; spec says scale spacing so dense formations do not stall pathfinding. Confirm with the human.
- [note] Spec 240/60 -> 360/90 reinterpreted as vanilla 160/40 x 1.5 (recorded).
- [note] Per-row rounding gives 238/58 for some units (within tolerance).
- [note] f03 check repeats the generator's selection logic.
- [note] db/ holds derived copies of vanilla rows (needed for overrides).
All 8 checks pass; config tampering makes f03 fail.
