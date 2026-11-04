# Phase 2.10b results (research iteration 2.11)

Updated 2026-11-04 17:56 CET. **Status: running; development results partial.** Run 2026-11-04 13:47 to 2026-11-05 09:47 CET. Page: https://claude.ai/artifact/BpqkyYjw62bPefqKMDDkNC. Method: `PHASE_2_10B_METHOD.md`; plan and gates: `PLAN_210B.md`; decisions: `DECISIONS_210B.md`. Simulation only. Development-panel numbers are not official results; the official matrix is run once, after the freeze.

## Verdict

Pending: no official result yet. Development results below.

## Early ablations (development panel, Phase 2.10 frozen controller under the 2.10b protocol)

Details: `EARLY_ABLATIONS_210B.md`. Episode cap, 140 valid trials: 300 ticks 64/140 (45.7 %), 400 67/140 (47.9 %), 600 76/140 (54.3 %), 800 78/140 (55.7 %); repose 300 -> 800: 14/52 (26.9 %) -> 22/52 (42.3 %). Median success tick 101.5.
- K = 24: 76/140 (54.3 %) on 140 trials; paired vs K = 24: 0.0 points [0.0, 0.0] (0 only K / 0 only 24); planning 374.0 ms per call.
- K = 48: 72/131 (55.0 %) on 131 trials; paired vs K = 24: -1.5 points [-7.6, 4.6] (9 only K / 11 only 24); planning 684.0 ms per call.
- K = 96: 78/130 (60.0 %) on 130 trials; paired vs K = 24: 3.1 points [-3.9, 10.0] (14 only K / 10 only 24); planning 1140.0 ms per call.
- K = 192: 81/130 (62.3 %) on 130 trials; paired vs K = 24: 5.4 points [-1.5, 13.1] (15 only K / 8 only 24); planning 1706.0 ms per call.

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
| M0 · Phase 2.10 controller (24 scored, original order) | 140 | 76/140 (54.3 %) | 51.4 % | 57.4 % | 40.4 % | 45.6 % | - | 374 |
| M1 · 48 scored proposals | 132 | 73/132 (55.3 %) | 48.6 % | 63.3 % | 38.6 % | 51.7 % | -1.5 [-7.6, 4.6], 9/11 | 688 |
| M2 · 256 cheap → distance pre-rank → 24 | 93 | 52/93 (55.9 %) | 51.4 % | 71.4 % | 32.1 % | 47.2 % | 0.0 [-8.6, 7.5], 8/8 | 717 |
| M3 · 256 cheap → V pre-rank → 24 | 96 | 61/96 (63.5 %) | 58.3 % | 79.2 % | 50.0 % | 52.8 % | 6.2 [-2.1, 14.6], 11/5 | 765 |
| M4 · original + terminal V | 91 | 50/91 (54.9 %) | 51.4 % | 68.4 % | 42.9 % | 38.9 % | -1.1 [-6.6, 4.4], 3/4 | 431 |
| M5 · V pre-rank + terminal V | 93 | 56/93 (60.2 %) | 55.6 % | 76.2 % | 39.3 % | 47.2 % | 4.3 [-3.2, 12.9], 9/5 | 849 |

## H2 proposal coverage (offline, simulator-labelled)

First decision of 137 development trials; the same frozen pool of up to 256 cheap proposals ordered by four rankers; each ranker's first 12 feasible proposals (fixture sweep + IK) executed in the simulator from the saved state (privileged diagnostic). Union of all heads within tolerance after one primitive: 27 of 137 decisions; median initial error 162.6 deg-equivalent.

| ranker | head within tolerance | head with >= 20 deg-eq. progress | median best error in head |
|---|---|---|---|
| generator order (what M0 sees) | 13/137 | 96/137 | 117.4 |
| outcome-model successor distance (M2) | 25/137 | 119/137 | 106.2 |
| V of the outcome-model successor (M3) | 22/137 | 113/137 | 109.5 |
| random order | 10/137 | 100/137 | 115.9 |

## H1: transfer-guided play for new held tools

Downstream success on the B panel (banana and sponge on training objects, 96 trials, same planner):

| model | success | paired vs P0 uniform 40k | paired vs P3 library 40k |
|---|---|---|---|
| c5w (no adaptation) | 59/96 (61.5 %) | - | - |
| r0 | 18/27 (66.7 %) | - | - |

## Failure taxonomy (Phase 2.10 controller, development panel, 600 ticks)

64 failed valid trials: face change missed 37, safety stop (tcp_out_of_workspace) 8, object lost 8, support lost (tipped over) 7, partial progress 2, close, not held 1, no progress 1. By family: reorientation: face change missed 17, safety stop (tcp_out_of_workspace) 5, support lost (tipped over) 4, object lost 3; reposition: safety stop (tcp_out_of_workspace) 1, close, not held 1, object lost 1, partial progress 1; repose: face change missed 20, object lost 4, support lost (tipped over) 3, safety stop (tcp_out_of_workspace) 2, partial progress 1, no progress 1.
