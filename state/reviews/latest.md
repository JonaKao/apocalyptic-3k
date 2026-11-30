# Review F7 (iteration 2): PASS

Notes only:
- Nearest friendly settlement includes allies' settlements (consistent with the allies decision).
- A stationary army is only re-checked on its own turn start / move: enemy moves onto its line are detected next turn.
- C.at_war has no own pcall (listener pcall catches); rebels may not count as at war.
- O(armies^2) per turn; watch end-turn time.
- progress.md said 18 tests; there are 21.
- f07 check only notes drains differing from -30/-18; AI-softer rule enforced.
All 12 checks pass.
