# Phase 2.10b results (research iteration 2.11)

Updated 2026-11-05 08:18 CET. **Status: final for the frozen controller; post-hoc iterative subset complete; videos rendering.** Run 2026-11-04 13:47 to 2026-11-05 09:47 CET. Page: https://claude.ai/artifact/BpqkyYjw62bPefqKMDDkNC. Method: `PHASE_2_10B_METHOD.md`; plan and gates: `PLAN_210B.md`; decisions: `DECISIONS_210B.md`. Simulation only. Development-panel numbers are not official results; the official matrix is run once, after the freeze.

## Verdict

**Both 80 % targets are missed.** Frozen 2.10b controller on the official matrix (1,075 valid trials): in-domain 112/179 (62.6 %, macro 62.7 %), out-of-domain 524/896 (58.5 %, macro 58.4 %); level with the Phase 2.10 controller under the same protocol (65.4 / 59.0 %; paired -0.9 points [-2.6, 0.7]). Reposition is largely solved (about 87-90 %), repose is about 33 %; support-face changes are the bottleneck. **H1 (transfer-guided play) is not supported:** at equal budgets the geometry-aware transfer arm is not better than uniform play in world-model error on the new tools, only marginally better than its shuffled-atlas control. **H2 (play-learned reachability):** calibrated on held-out objects and better than goal distance at longer horizons; as an MPC proposal ranker it is +3.7 points [-0.7, +8.5] on 295 development trials and clearly better than distance ranking of the same pool, but it did not pass the pre-declared selection bar and is not in the frozen controller; as a play guide it is within seed noise. More scored proposals (48-192) and longer episodes (800) add at most a few points. After the freeze, on the user's request, development-guided improvement (value-guided proposal ranking + holding near the goal) was run once on the now-seen official matrix: 357/537 (66.5 %), ID 69.7 %, OOD 65.8 %, paired vs the frozen controller 9.7 points [5.8, 13.6] on 537 trials (declared subset: the first 15 trials of every cell); a seen-test-set result, reported separately.

## Early ablations (development panel, Phase 2.10 frozen controller under the 2.10b protocol)

Details: `EARLY_ABLATIONS_210B.md`. Episode cap, 144 valid trials: 300 ticks 65/144 (45.1 %), 400 68/144 (47.2 %), 600 79/144 (54.9 %), 800 82/144 (56.9 %); repose 300 -> 800: 15/56 (26.8 %) -> 26/56 (46.4 %). Median success tick 104.0.
- K = 24: 79/144 (54.9 %) on 144 trials; paired vs K = 24: 0.0 points [0.0, 0.0] (0 only K / 0 only 24); planning 376.0 ms per call.
- K = 48: 77/144 (53.5 %) on 144 trials; paired vs K = 24: -1.4 points [-7.6, 4.9] (10 only K / 12 only 24); planning 714.0 ms per call.
- K = 96: 85/144 (59.0 %) on 144 trials; paired vs K = 24: 4.2 points [-3.5, 11.1] (17 only K / 11 only 24); planning 1199.0 ms per call.
- K = 192: 86/144 (59.7 %) on 144 trials; paired vs K = 24: 4.9 points [-2.1, 11.1] (16 only K / 9 only 24); planning 1847.0 ms per call.

## H2: reachability V from play (held-out objects)

| goals | AUC h1 V / distance | h2 | h4 | Brier h2 V / distance |
|---|---|---|---|---|
| all | 0.948 / 0.933 | 0.943 / 0.920 | 0.944 / 0.904 | 0.095 / 0.108 |
| achieved_goals | 0.881 / 0.867 | 0.864 / 0.863 | 0.963 / 0.909 | 0.113 / 0.131 |
| distractors | 0.928 / 0.921 | 0.900 / 0.888 | 0.873 / 0.864 | 0.077 / 0.085 |
| support_change | 0.904 / 0.802 | 0.884 / 0.759 | 0.887 / 0.724 | 0.060 / 0.075 |
| with_fixture | 0.949 / 0.936 | 0.943 / 0.922 | 0.943 / 0.906 | 0.094 / 0.106 |

## H2 in closed loop (development panel, 600 ticks)

| planner | trials | success | ID | OOD | repose | fixture | paired vs M0 (points [CI], only/only) | planning ms |
|---|---|---|---|---|---|---|---|---|
| M0 · Phase 2.10 controller (24 scored, original order) | 144 | 79/144 (54.9 %) | 51.4 % | 58.3 % | 42.9 % | 47.2 % | - | 376 |
| M1 · 48 scored proposals | 144 | 77/144 (53.5 %) | 48.6 % | 58.3 % | 37.5 % | 48.6 % | -1.4 [-7.6, 4.9], 10/12 | 714 |
| M2 · 256 cheap → distance pre-rank → 24 | 144 | 80/144 (55.6 %) | 51.4 % | 59.7 % | 41.1 % | 51.4 % | 0.7 [-5.6, 6.2], 10/9 | 888 |
| M3 · 256 cheap → V pre-rank → 24 | 144 | 84/144 (58.3 %) | 58.3 % | 58.3 % | 44.6 % | 51.4 % | 3.5 [-2.8, 9.7], 13/8 | 931 |
| M4 · original + terminal V | 144 | 77/144 (53.5 %) | 51.4 % | 55.6 % | 44.6 % | 45.8 % | -1.4 [-5.6, 2.8], 4/6 | 514 |
| M5 · V pre-rank + terminal V | 144 | 82/144 (56.9 %) | 55.6 % | 58.3 % | 41.1 % | 50.0 % | 2.1 [-4.2, 7.6], 11/8 | 1036 |

## H2 proposal coverage (offline, simulator-labelled)

First decision of 137 development trials; the same frozen pool of up to 256 cheap proposals ordered by four rankers; each ranker's first 12 feasible proposals (fixture sweep + IK) executed in the simulator from the saved state (privileged diagnostic). Union of all heads within tolerance after one primitive: 27 of 137 decisions; median initial error 162.6 deg-equivalent.

| ranker | head within tolerance | head with >= 20 deg-eq. progress | median best error in head |
|---|---|---|---|
| generator order (what M0 sees) | 13/137 | 96/137 | 117.4 |
| outcome-model successor distance (M2) | 25/137 | 119/137 | 106.2 |
| V of the outcome-model successor (M3) | 22/137 | 113/137 | 109.5 |
| random order | 10/137 | 100/137 | 115.9 |

## H1: transfer-guided play for new held tools

World-model error on the fixed validation panel (uniform B play on 3 other training objects; 113 rollouts; combined error rot/30 deg + pos/3 cm, free-running; 'mode-balanced' = mean over realised motion classes):

| model | B data | all @10 | all @30 | mode-balanced @30 | tipped @30 | fixture contact @30 | all @60 |
|---|---|---|---|---|---|---|---|
| c5w | c5w, no adaptation | 0.58 | 1.22 | 1.323 | None | 2.148 | 1.556 |
| r0 | base replay only | 0.576 | 1.316 | 1.42 | None | 2.253 | 1.779 |
| A40 | P0 uniform, 40k ticks | 0.577 | 1.238 | 1.332 | None | 2.121 | 1.56 |
| B40 | P1 disagreement, 40k ticks | 0.584 | 1.303 | 1.4 | None | 2.242 | 1.678 |
| C40 | P2 disagreement + novelty, 40k ticks | 0.579 | 1.3 | 1.363 | None | 2.198 | 1.543 |
| D40 | P3 Phase 2.10 library, 40k ticks | 0.577 | 1.293 | 1.38 | None | 2.165 | 1.719 |
| E40 | P4 atlas transfer (new), 40k ticks | 0.573 | 1.299 | 1.367 | None | 2.188 | 1.681 |
| F40 | P5 shuffled atlas (control), 40k ticks | 0.575 | 1.327 | 1.409 | None | 2.275 | 1.773 |
| G40 | H2-play: E + V-guided goals, 40k ticks | 0.573 | 1.281 | 1.388 | None | 2.232 | 1.723 |
| H40 | H2-play: E + distance-guided goals, 40k ticks | 0.579 | 1.326 | 1.436 | None | 2.279 | 1.665 |
| A20 | P0 uniform, 20k ticks | 0.581 | 1.275 | 1.386 | None | 2.218 | 1.756 |
| E20 | P4 atlas transfer (new), 20k ticks | 0.582 | 1.295 | 1.435 | None | 2.374 | 1.675 |
| D20 | P3 Phase 2.10 library, 20k ticks | 0.568 | 1.289 | 1.41 | None | 2.292 | 1.591 |
| F20 | P5 shuffled atlas (control), 20k ticks | 0.582 | 1.318 | 1.43 | None | 2.333 | 1.686 |
| A5 | P0 uniform, 5k ticks | 0.576 | 1.264 | 1.366 | None | 2.234 | 1.736 |
| E5 | P4 atlas transfer (new), 5k ticks | 0.576 | 1.296 | 1.414 | None | 2.296 | 1.693 |
| A40_s2 | P0 uniform, 40k ticks, 2nd optimisation seed | 0.569 | 1.268 | 1.369 | None | 2.195 | 1.684 |
| E40_s2 | P4 atlas transfer (new), 40k ticks, 2nd optimisation seed | 0.573 | 1.297 | 1.356 | None | 2.158 | 1.693 |
| D40_s2 | P3 Phase 2.10 library, 40k ticks, 2nd optimisation seed | 0.569 | 1.243 | 1.338 | None | 2.196 | 1.634 |
| F40_s2 | P5 shuffled atlas (control), 40k ticks, 2nd optimisation seed | 0.572 | 1.31 | 1.369 | None | 2.135 | 1.668 |

Downstream success on the B panel (banana and sponge on training objects, 96 trials, same planner):

| model | success | paired vs P0 uniform 40k | paired vs P3 library 40k |
|---|---|---|---|
| c5w (no adaptation) | 59/96 (61.5 %) | -1.0 [-7.3, 5.2] (4/5) | -3.1 [-10.4, 4.2] (5/8) |
| r0 | 24/36 (66.7 %) | 0.0 [-8.3, 8.3] (1/1) | -5.6 [-16.7, 5.6] (1/3) |
| A40 | 60/96 (62.5 %) | - | -2.1 [-9.4, 5.2] (5/7) |
| B40 | 7/12 (58.3 %) | 0.0 [0.0, 0.0] (0/0) | -8.3 [-25.0, 0.0] (0/1) |
| C40 | 8/12 (66.7 %) | 8.3 [0.0, 25.0] (1/0) | 0.0 [0.0, 0.0] (0/0) |
| D40 | 62/96 (64.6 %) | 2.1 [-5.2, 9.4] (7/5) | - |
| E40 | 60/96 (62.5 %) | 0.0 [-5.2, 5.2] (3/3) | -2.1 [-8.3, 5.2] (5/7) |
| F40 | 41/69 (59.4 %) | -2.9 [-11.6, 5.8] (3/5) | -5.8 [-13.0, 1.4] (1/5) |
| G40 | 6/12 (50.0 %) | -8.3 [-25.0, 0.0] (0/1) | -16.7 [-41.7, 0.0] (0/2) |
| H40 | 5/9 (55.6 %) | 11.1 [0.0, 33.3] (1/0) | 0.0 [0.0, 0.0] (0/0) |

## Fixture utility (paired, same goals)

Development trials with one fixture, run again with the box removed (same start and goal; Phase 2.10 controller): with the fixture 34/72, without 39/72; paired -6.9 points [-15.3, 1.4]: the fixture helped in 2 trials and hindered in 7. reorientation: 10 with / 14 without of 28; reposition: 14 with / 15 without of 16; repose: 10 with / 10 without of 28. Fixture-affordance proposals (drive into / brace against / slide along / pivot on the box) instead of collision avoidance only: 35/72, paired 1.4 [-6.9, 9.7] (5/4). A single passive fixture did not show positive utility; it obstructs slightly more often than it helps.

## Official evaluation

Frozen 2.10b controller (c10b world model + Phase 2.10 planner) on 1075 valid trials; baseline (Phase 2.10 frozen controller, same protocol) on 1075. Success within 30 deg / 3 cm, 600 ticks.

| | ours | baseline |
|---|---|---|
| ID (micro) | 112/179 (62.6 %) | 117/179 (65.4 %) |
| ID macro over families (target 80 %) | 62.7 % | 65.5 % |
| ID · reorientation | 39/60 (65.0 %) | 42/60 (70.0 %) |
| ID · reposition | 53/59 (89.8 %) | 54/59 (91.5 %) |
| ID · repose | 20/60 (33.3 %) | 21/60 (35.0 %) |
| OOD (micro) | 524/896 (58.5 %) | 529/896 (59.0 %) |
| OOD macro over families (target 80 %) | 58.4 % | 59.0 % |
| OOD · reorientation | 167/298 (56.0 %) | 174/298 (58.4 %) |
| OOD · reposition | 260/300 (86.7 %) | 266/300 (88.7 %) |
| OOD · repose | 97/298 (32.6 %) | 89/298 (29.9 %) |
| object held out | 314/539 (58.3 %) | 317/539 (58.8 %) |
| tool held out | 312/536 (58.2 %) | 313/536 (58.4 %) |
| fixture OOD | 212/358 (59.2 %) | 224/358 (62.6 %) |
| no fixture | 217/358 (60.6 %) | 218/358 (60.9 %) |
| in-domain fixture | 207/359 (57.7 %) | 204/359 (56.8 %) |
| all three held out | 52/89 (58.4 %) | 55/89 (61.8 %) |

Paired on 1075 trials both finished: -0.9 points [-2.6, 0.7], 38 only ours / 48 only baseline. By split: ID -2.8 [-6.7, 1.1] (179 trials); OOD -0.6 [-2.5, 1.3] (896 trials)

## Held-out world-model prediction (ID / OOD)

Held-out prediction pool (never trained on): uniform play in 12 groups = object ID/OOD x tool ID/OOD x fixture none/ID/OOD, 3 object-tool pairs each, 381 free-running rollouts from saved states. Combined error rot/30 deg + pos/3 cm (lower is better); rows = model, columns = subgroup, at 10 / 30 / 60 ticks.

At 10 ticks:

| model | all | obj:id | obj:ood | tool:id | tool:ood | fix:none | fix:id | fix:ood | tipped | fixture contact |
|---|---|---|---|---|---|---|---|---|---|---|
| no-motion baseline | 1.113 | 1.071 | 1.151 | 1.116 | 1.109 | 1.066 | 1.236 | 1.045 | 2.851 | 0.927 |
| Phase 2.8 model a | 0.549 | 0.504 | 0.591 | 0.554 | 0.544 | 0.604 | 0.591 | 0.43 | 1.555 | 0.485 |
| c5w (Phase 2.10) | 0.509 | 0.512 | 0.505 | 0.523 | 0.492 | 0.544 | 0.564 | 0.4 | 1.138 | 0.437 |
| c10b (2.10b, 15 tools) | 0.499 | 0.496 | 0.502 | 0.508 | 0.489 | 0.535 | 0.545 | 0.399 | 1.147 | 0.421 |

At 30 ticks:

| model | all | obj:id | obj:ood | tool:id | tool:ood | fix:none | fix:id | fix:ood | tipped | fixture contact |
|---|---|---|---|---|---|---|---|---|---|---|
| no-motion baseline | 1.859 | 1.829 | 1.883 | 1.953 | 1.728 | 1.828 | 1.97 | 1.753 | 4.555 | 1.827 |
| Phase 2.8 model a | 1.263 | 1.262 | 1.263 | 1.458 | 0.988 | 1.279 | 1.431 | 0.988 | 2.406 | 1.26 |
| c5w (Phase 2.10) | 1.12 | 1.022 | 1.198 | 1.275 | 0.902 | 1.13 | 1.3 | 0.84 | 2.303 | 1.024 |
| c10b (2.10b, 15 tools) | 1.119 | 1.02 | 1.198 | 1.273 | 0.903 | 1.103 | 1.337 | 0.83 | 2.328 | 1.08 |

At 60 ticks:

| model | all | obj:id | obj:ood | tool:id | tool:ood | fix:none | fix:id | fix:ood | tipped | fixture contact |
|---|---|---|---|---|---|---|---|---|---|---|
| no-motion baseline | 1.356 | 1.177 | 1.501 | 1.349 | 1.365 | 1.334 | 1.515 | 1.216 | - | 2.02 |
| Phase 2.8 model a | 1.659 | 1.592 | 1.713 | 1.864 | 1.442 | 1.926 | 1.931 | 0.939 | - | 1.811 |
| c5w (Phase 2.10) | 1.243 | 1.062 | 1.389 | 1.291 | 1.193 | 1.204 | 1.525 | 0.991 | - | 1.405 |
| c10b (2.10b, 15 tools) | 1.213 | 1.032 | 1.36 | 1.302 | 1.119 | 1.152 | 1.541 | 0.947 | - | 1.464 |


## Failure taxonomy (Phase 2.10 controller, development panel, 600 ticks)

65 failed valid trials: face change missed 37, safety stop (tcp_out_of_workspace) 8, object lost 8, support lost (tipped over) 7, partial progress 3, close, not held 1, no progress 1. By family: reorientation: face change missed 17, safety stop (tcp_out_of_workspace) 5, support lost (tipped over) 4, object lost 3; reposition: safety stop (tcp_out_of_workspace) 1, close, not held 1, object lost 1, partial progress 1; repose: face change missed 20, object lost 4, support lost (tipped over) 3, safety stop (tcp_out_of_workspace) 2, partial progress 2, no progress 1.
