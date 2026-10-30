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
