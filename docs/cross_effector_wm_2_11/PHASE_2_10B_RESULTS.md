# Phase 2.10b results (research iteration 2.11)

Updated 2026-11-04 14:51 CET. **Status: running; development results partial.** Run 2026-11-04 13:47 to 2026-11-05 09:47 CET. Page: https://claude.ai/artifact/BpqkyYjw62bPefqKMDDkNC. Method: `PHASE_2_10B_METHOD.md`; plan and gates: `PLAN_210B.md`; decisions: `DECISIONS_210B.md`. Simulation only. Development-panel numbers are not official results; the official matrix is run once, after the freeze.

## Verdict

Pending: no official result yet. Development results below.

## Early ablations (development panel, Phase 2.10 frozen controller under the 2.10b protocol)

Details: `EARLY_ABLATIONS_210B.md`. Episode cap, 139 valid trials: 300 ticks 64/139 (46.0 %), 400 67/139 (48.2 %), 600 76/139 (54.7 %), 800 78/139 (56.1 %); repose 300 -> 800: 14/52 (26.9 %) -> 22/52 (42.3 %). Median success tick 101.5.
- K = 24: 76/139 (54.7 %) on 139 trials; paired vs K = 24: 0.0 points [0.0, 0.0] (0 only K / 0 only 24); planning 370.0 ms per call.
- K = 48: 6/14 (42.9 %) on 14 trials; paired vs K = 24: -7.1 points [-28.6, 14.3] (1 only K / 2 only 24); planning 562.0 ms per call.
- K = 96: 6/12 (50.0 %) on 12 trials; paired vs K = 24: -8.3 points [-33.3, 16.7] (1 only K / 2 only 24); planning 849.0 ms per call.
- K = 192: 7/10 (70.0 %) on 10 trials; paired vs K = 24: 10.0 points [-20.0, 50.0] (2 only K / 1 only 24); planning 1450.0 ms per call.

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
| M0 · Phase 2.10 controller (24 scored, original order) | 139 | 76/139 (54.7 %) | 51.4 % | 58.2 % | 40.4 % | 46.3 % | - | 370 |
| M1 · 48 scored proposals | 14 | 6/14 (42.9 %) | 42.9 % | None % | None % | None % | -7.1 [-28.6, 14.3], 1/2 | 562 |
| M2 · 256 cheap → distance pre-rank → 24 | 6 | 3/6 (50.0 %) | 50.0 % | None % | None % | None % | -16.7 [-50.0, 0.0], 0/1 | 517 |
| M3 · 256 cheap → V pre-rank → 24 | 8 | 5/8 (62.5 %) | 62.5 % | None % | None % | None % | 0.0 [-37.5, 37.5], 1/1 | 848 |
| M4 · original + terminal V | 5 | 4/5 (80.0 %) | 80.0 % | None % | None % | None % | 0.0 [0.0, 0.0], 0/0 | 403 |
| M5 · V pre-rank + terminal V | 6 | 4/6 (66.7 %) | 66.7 % | None % | None % | None % | 0.0 [0.0, 0.0], 0/0 | 614 |

## Failure taxonomy (Phase 2.10 controller, development panel, 600 ticks)

63 failed valid trials: face change missed 37, safety stop (tcp_out_of_workspace) 8, object lost 8, support lost (tipped over) 6, partial progress 2, close, not held 1, no progress 1. By family: reorientation: face change missed 17, safety stop (tcp_out_of_workspace) 5, support lost (tipped over) 3, object lost 3; reposition: safety stop (tcp_out_of_workspace) 1, close, not held 1, object lost 1, partial progress 1; repose: face change missed 20, object lost 4, support lost (tipped over) 3, safety stop (tcp_out_of_workspace) 2, partial progress 1, no progress 1.
