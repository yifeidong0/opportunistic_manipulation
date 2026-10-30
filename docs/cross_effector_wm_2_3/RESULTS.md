# Phase 2.3 results (in progress)

Page: https://claude.ai/artifact/FFVQmWWDXteFwTNCv2QV2y · branch `oct_30_cross_effector_wm_2_3` · baseline commit b8909ba.
Frozen Phase 2.2 reference @300 control steps: library-only G1–G4 76/120 (63 %) in-domain, 43/75 (57 %) held-out; hybrid 62/120 / 42/75; oracle 83/120; flip90 12/40.

## Gate 0 (done)
- Smoke reproduction of lib1234 @300 apple (3 trials): identical to the archived cell.
- Contact channels: cube contacts per tick with pair {robot, table, step}, point, normal, impulse, separation, other-body velocity. Not available: friction forces, effector–fixture contacts (marked unavailable, not invented).
- Fixture use in Phase 2.2 generic play (apple, G1): fixture contact 7 % of ticks, 2.4 useful fixture spans / 1 000 ticks, 1.75 flips / 1 000 (0.19 with fixture); Phase 2.1 hand-designed play: 18 %, 5.0, 9.5 (2.0).
- Flip-failure taxonomy (130 trials @300): tilted but stuck 27 %, never tilted 21 %, success 27 %, wrong face 13 %, fell back 12 %; hard effectors: stuck 48 %, never tilted 28 %.

## Gate 1 (running)
(filled when the 24 play cells finish)

## Gate 1 (done 19:34) — fixture-aware start distribution: not supported as the only change
Equal budget (8 000 ticks), same seed library (G1–G4), seeds 41–43, mean ± sd over seeds, per 1 000 ticks:

| effector | arm | fixture-contact ticks | useful fixture spans | pivot ticks | flips | flips with fixture |
|---|---|---|---|---|---|---|
| apple | uniform | 8 % | 6.4 ± 0.6 | 16.1 | 4.5 ± 0.5 | 1.3 |
| apple | fixture-aware | 10 % | 6.4 ± 2.2 | 15.0 | 3.7 ± 0.7 | 1.1 |
| marker | uniform | 10 % | 5.9 ± 1.5 | 10.5 | 1.2 | 0.6 |
| marker | fixture-aware | 9 % | 4.1 ± 0.8 | 9.2 | 1.2 | 0.5 |
| sugar box | uniform | 10 % | 3.9 ± 0.7 | 11.5 | 1.1 | 0.7 |
| sugar box | fixture-aware | 12 % | 4.8 ± 1.2 | 11.6 | 0.8 | 0.5 |
| fork | uniform | 4 % | 1.6 ± 0.7 | 3.8 | 0.21 | 0.04 |
| fork | fixture-aware | 13 % | 4.1 ± 1.9 | 9.4 | 0.12 | 0.12 |

Starting episodes beside or leaning on the fixture raises fixture contact only for the fork (4 → 13 % of ticks, useful spans
1.6 → 4.1 /k) and changes nothing for the other three; flips per tick do not increase anywhere. The proposal distribution, not the
start state, decides whether the fixture is used: with the same generator the tool simply pushes the object away from the fixture
as often as into it. Gate-1 decision: not adopted alone; a fixture-aware *proposal* bias (motion into / along the measured
constraint normal, contact points on the face facing away from the fixture) is tested next (gate 1b) at the same budget.
