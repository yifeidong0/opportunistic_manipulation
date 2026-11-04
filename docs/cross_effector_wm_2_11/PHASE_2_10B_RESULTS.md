# Phase 2.10b results (research iteration 2.11)

Updated 2026-11-04 18:52 CET. **Status: running; early ablations complete; development results partial.** Run 2026-11-04 13:47 to 2026-11-05 09:47 CET. Page: https://claude.ai/artifact/BpqkyYjw62bPefqKMDDkNC. Method: `PHASE_2_10B_METHOD.md`; plan and gates: `PLAN_210B.md`; decisions: `DECISIONS_210B.md`. Simulation only. Development-panel numbers are not official results; the official matrix is run once, after the freeze.

## Verdict

Pending: no official result yet. Development results below.

## Early ablations (development panel, Phase 2.10 frozen controller under the 2.10b protocol)

Details: `EARLY_ABLATIONS_210B.md`. Episode cap, 140 valid trials: 300 ticks 64/140 (45.7 %), 400 67/140 (47.9 %), 600 76/140 (54.3 %), 800 78/140 (55.7 %); repose 300 -> 800: 14/52 (26.9 %) -> 22/52 (42.3 %). Median success tick 101.5.
- K = 24: 76/140 (54.3 %) on 140 trials; paired vs K = 24: 0.0 points [0.0, 0.0] (0 only K / 0 only 24); planning 374.0 ms per call.
- K = 48: 73/140 (52.1 %) on 140 trials; paired vs K = 24: -2.1 points [-8.6, 4.3] (9 only K / 12 only 24); planning 699.0 ms per call.
- K = 96: 82/140 (58.6 %) on 140 trials; paired vs K = 24: 4.3 points [-2.1, 11.4] (16 only K / 10 only 24); planning 1187.0 ms per call.
- K = 192: 83/140 (59.3 %) on 140 trials; paired vs K = 24: 5.0 points [-2.1, 11.4] (15 only K / 8 only 24); planning 1801.0 ms per call.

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
| M1 · 48 scored proposals | 144 | 77/144 (53.5 %) | 48.6 % | 58.3 % | 37.5 % | 48.6 % | -2.1 [-8.6, 4.3], 9/12 | 714 |
| M2 · 256 cheap → distance pre-rank → 24 | 112 | 61/112 (54.5 %) | 51.4 % | 60.0 % | 40.5 % | 45.0 % | -0.9 [-8.0, 6.2], 8/9 | 783 |
| M3 · 256 cheap → V pre-rank → 24 | 115 | 68/115 (59.1 %) | 58.3 % | 60.5 % | 47.6 % | 48.8 % | 4.3 [-2.6, 11.3], 11/6 | 862 |
| M4 · original + terminal V | 113 | 59/113 (52.2 %) | 51.4 % | 53.7 % | 45.2 % | 36.6 % | -2.7 [-8.0, 2.7], 3/6 | 481 |
| M5 · V pre-rank + terminal V | 110 | 65/110 (59.1 %) | 55.6 % | 65.8 % | 42.9 % | 50.0 % | 2.7 [-4.5, 9.1], 10/7 | 918 |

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
| E40 | 3/6 (50.0 %) | - | - |

## Failure taxonomy (Phase 2.10 controller, development panel, 600 ticks)

64 failed valid trials: face change missed 37, safety stop (tcp_out_of_workspace) 8, object lost 8, support lost (tipped over) 7, partial progress 2, close, not held 1, no progress 1. By family: reorientation: face change missed 17, safety stop (tcp_out_of_workspace) 5, support lost (tipped over) 4, object lost 3; reposition: safety stop (tcp_out_of_workspace) 1, close, not held 1, object lost 1, partial progress 1; repose: face change missed 20, object lost 4, support lost (tipped over) 3, safety stop (tcp_out_of_workspace) 2, partial progress 1, no progress 1.
