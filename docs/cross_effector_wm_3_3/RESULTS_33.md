# Phase 3.3 results — free exploration toward 80 % with physically grasped tools

Updated 2026-11-09 01:59 CET. **Status: PARTIAL.** Built by `scripts/v33/page33.py` from the records on disk (commit d3bf311). Plan: `PLAN_33.md`; log: `RUN_LOG_33.md`; report: `REPORT_33.md`.

## 1. Benchmark: Phase 3.3 method (a1) vs Phase 3.2 method (w32) on the Phase 3.2 benchmark, physical grasp

Phase 3.3 method: BUG FIX (flag arc_tip): rotation-following contacts rotate the tool's contact point about the pivot instead of the TCP (old: tool contact point off the material arc by a median 15 cm, max 22 cm, 18 proposals checked offline 23:55)

Records: 369/1176 benchmark trials (1,176 requested). Same trial list, same acquisition / transport / settle procedure, same success rule (30° / 3 cm, 3 settled ticks, tool retained). The benchmark was evaluated before (Phase 3.2): *previously evaluated*, not pristine; no tuning on it in Phase 3.3 (development on DEVSET_33).

| split | Phase 3.2 method SR over valid [95 % Wilson] | Phase 3.3 method SR over valid | paired: trials valid for both | 3.3 / 3.2 SR (%) | Δ pp [paired bootstrap 95 %] | discordant (3.3 only / 3.2 only) | McNemar p |
|---|---|---|---|---|---|---|---|
| seen grasps (ID) | 61/121 = 50.4 % [41.6, 59.2] | 65/122 = 53.3 % [44.5, 61.9] | 118 | 53.4 / 49.2 | +4.2 [-2.5, +10.2] | 10 / 5 | 0.302 |
| held-out grasp families (OOD) | 59/123 = 48.0 % [39.3, 56.7] | 65/123 = 52.8 % [44.1, 61.4] | 119 | 52.1 / 48.7 | +3.4 [-2.5, +9.2] | 9 / 5 | 0.424 |
| all | 120/244 = 49.2 % [43.0, 55.4] | 130/245 = 53.1 % [46.8, 59.2] | 237 | 52.7 / 48.9 | +3.8 [-0.4, +8.4] | 19 / 10 | 0.136 |

SR columns are over each run's own valid trials (validity = the pre-registered invalid-start rule, evaluated per run); the paired columns use trials valid in both runs.

### By goal stratum

| group | 3.2 SR | 3.3 SR | paired n | 3.3 / 3.2 (%) | Δ pp [95 %] | discordant | McNemar p | 3.3 drops / 3.2 drops |
|---|---|---|---|---|---|---|---|---|
| reorientation · face | 6/50 = 12.0 % [5.6, 23.8] | 11/53 = 20.8 % [12.0, 33.5] | 50 | 20.0 / 12.0 | +8.0 [-2.0, +18.0] | 6 / 2 | 0.289 | 8 / 8 |
| reorientation · yaw | 27/41 = 65.9 % [50.5, 78.4] | 34/45 = 75.6 % [61.3, 85.8] | 41 | 75.6 / 65.9 | +9.8 [-4.9, +26.8] | 8 / 4 | 0.388 | 2 / 8 |
| repose · face | 2/45 = 4.4 % [1.2, 14.8] | 1/45 = 2.2 % [0.4, 11.6] | 45 | 2.2 / 4.4 | -2.2 [-8.9, +4.4] | 1 / 2 | 1.000 | 6 / 9 |
| repose · yaw | 15/32 = 46.9 % [30.9, 63.6] | 18/33 = 54.5 % [38.0, 70.2] | 32 | 53.1 / 46.9 | +6.2 [-9.4, +21.9] | 4 / 2 | 0.688 | 2 / 1 |
| reposition | 66/69 = 95.7 % [88.0, 98.5] | 66/69 = 95.7 % [88.0, 98.5] | 69 | 95.7 / 95.7 | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 | 2 / 2 |

### By tool

| group | 3.2 SR | 3.3 SR | paired n | 3.3 / 3.2 (%) | Δ pp [95 %] | discordant | McNemar p | 3.3 drops / 3.2 drops |
|---|---|---|---|---|---|---|---|---|
| 030_fork | 24/53 = 45.3 % [32.7, 58.5] | 27/54 = 50.0 % [37.1, 62.9] | 53 | 50.9 / 45.3 | +5.7 [+0.0, +13.2] | 3 / 0 | 0.250 | 10 / 5 |
| 031_spoon | 27/51 = 52.9 % [39.5, 65.9] | 31/51 = 60.8 % [47.1, 73.0] | 51 | 60.8 / 52.9 | +7.8 [-2.0, +19.6] | 6 / 2 | 0.289 | 1 / 6 |
| 032_knife | 25/50 = 50.0 % [36.6, 63.4] | 29/52 = 55.8 % [42.3, 68.4] | 50 | 56.0 / 50.0 | +6.0 [-6.0, +18.0] | 6 / 3 | 0.508 | 2 / 7 |
| 033_spatula | 22/49 = 44.9 % [31.9, 58.7] | 24/50 = 48.0 % [34.8, 61.5] | 49 | 46.9 / 44.9 | +2.0 [-8.2, +12.2] | 4 / 3 | 1.000 | 0 / 3 |
| 035_power_drill | 8/17 = 47.1 % [26.2, 69.0] | 9/19 = 47.4 % [27.3, 68.3] | 17 | 41.2 / 47.1 | -5.9 [-17.6, +0.0] | 0 / 1 | 1.000 | 7 / 6 |
| 037_scissors | 2/2 = 100.0 % [34.2, 100.0] | 2/2 = 100.0 % [34.2, 100.0] | 2 | 100.0 / 100.0 | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 | 0 / 0 |
| 065-a_cups | 8/15 = 53.3 % [30.1, 75.2] | 8/17 = 47.1 % [26.2, 69.0] | 15 | 46.7 / 53.3 | -6.7 [-20.0, +0.0] | 0 / 1 | 1.000 | 0 / 1 |

### By grasp family

| group | 3.2 SR | 3.3 SR | paired n | 3.3 / 3.2 (%) | Δ pp [95 %] | discordant | McNemar p | 3.3 drops / 3.2 drops |
|---|---|---|---|---|---|---|---|---|
| A-handle | 13/20 = 65.0 % [43.3, 81.9] | 13/21 = 61.9 % [40.9, 79.2] | 20 | 65.0 / 65.0 | +0.0 [-15.0, +15.0] | 1 / 1 | 1.000 | 1 / 1 |
| A-head | 12/25 = 48.0 % [30.0, 66.5] | 15/26 = 57.7 % [38.9, 74.5] | 25 | 56.0 / 48.0 | +8.0 [-12.0, +28.0] | 4 / 2 | 0.688 | 2 / 5 |
| T-handle | 44/99 = 44.4 % [35.0, 54.3] | 49/101 = 48.5 % [39.0, 58.1] | 99 | 48.5 / 44.4 | +4.0 [-2.0, +10.1] | 6 / 2 | 0.289 | 11 / 13 |
| T-head | 14/32 = 43.8 % [28.2, 60.7] | 17/33 = 51.5 % [35.2, 67.5] | 32 | 53.1 / 43.8 | +9.4 [+0.0, +21.9] | 3 / 0 | 0.250 | 1 / 1 |
| T-mid | 33/61 = 54.1 % [41.7, 66.0] | 36/64 = 56.2 % [44.1, 67.7] | 61 | 54.1 / 54.1 | +0.0 [-9.8, +9.8] | 5 / 5 | 1.000 | 5 / 8 |

### By constraint type

| group | 3.2 SR | 3.3 SR | paired n | 3.3 / 3.2 (%) | Δ pp [95 %] | discordant | McNemar p | 3.3 drops / 3.2 drops |
|---|---|---|---|---|---|---|---|---|
| block | 11/32 = 34.4 % [20.4, 51.7] | 14/32 = 43.8 % [28.2, 60.7] | 32 | 43.8 / 34.4 | +9.4 [+0.0, +21.9] | 3 / 0 | 0.250 | 1 / 3 |
| channel | 10/27 = 37.0 % [21.5, 55.8] | 13/27 = 48.1 % [30.7, 66.0] | 27 | 48.1 / 37.0 | +11.1 [+0.0, +25.9] | 3 / 0 | 0.250 | 5 / 5 |
| corner | 15/27 = 55.6 % [37.3, 72.4] | 16/27 = 59.3 % [40.7, 75.5] | 27 | 59.3 / 55.6 | +3.7 [-7.4, +18.5] | 2 / 1 | 1.000 | 1 / 6 |
| gap | 19/33 = 57.6 % [40.8, 72.8] | 23/35 = 65.7 % [49.2, 79.2] | 33 | 66.7 / 57.6 | +9.1 [-3.0, +21.2] | 4 / 1 | 0.375 | 3 / 3 |
| none | 13/28 = 46.4 % [29.5, 64.2] | 14/30 = 46.7 % [30.2, 63.9] | 28 | 46.4 / 46.4 | +0.0 [-14.3, +14.3] | 2 / 2 | 1.000 | 3 / 2 |
| rail | 15/28 = 53.6 % [35.8, 70.5] | 16/30 = 53.3 % [36.1, 69.8] | 28 | 50.0 / 53.6 | -3.6 [-14.3, +7.1] | 1 / 2 | 1.000 | 1 / 3 |
| step | 16/30 = 53.3 % [36.1, 69.8] | 17/30 = 56.7 % [39.2, 72.6] | 30 | 56.7 / 53.3 | +3.3 [-6.7, +13.3] | 2 / 1 | 1.000 | 4 / 4 |
| wall | 17/32 = 53.1 % [36.4, 69.1] | 17/34 = 50.0 % [34.1, 65.9] | 32 | 50.0 / 53.1 | -3.1 [-15.6, +9.4] | 2 / 3 | 1.000 | 2 / 2 |

### Failure taxonomy (trials valid for both)

| failure | Phase 3.2 method | Phase 3.3 method |
|---|---|---|
| drop | 28 | 20 |
| timeout | 73 | 73 |
| cube_lost | 15 | 14 |
| tcp_out_of_workspace | 5 | 5 |
| unsafe_force | 0 | 0 |
| other | 0 | 0 |

### Mechanism: executed primitives on the same trials (decision log)

Contact = ticks with a tool–object contact force > 0.3 N during the primitive; tilt = largest change of the object's gravity direction (body frame) during it.

| goal | primitive | method | executions | median contact ticks | no contact at all | tilt > 20° |
|---|---|---|---|---|---|---|
| face | arc | Phase 3.2 | 746 | 2 | 26 % | 8 % |
| face | arc | Phase 3.3 | 849 | 2 | 27 % | 11 % |
| face | push | Phase 3.2 | 157 | 7 | 12 % | 11 % |
| face | push | Phase 3.3 | 165 | 8 | 12 % | 14 % |
| face | rise | Phase 3.2 | 146 | 6 | 16 % | 23 % |
| face | rise | Phase 3.3 | 139 | 6 | 20 % | 20 % |
| face | mem | Phase 3.2 | 109 | 9 | 6 % | 24 % |
| face | mem | Phase 3.3 | 163 | 5 | 5 % | 24 % |
| face | retry | Phase 3.2 | 117 | 8 | 5 % | 20 % |
| face | retry | Phase 3.3 | 100 | 7 | 6 % | 37 % |
| face | geo | Phase 3.2 | 122 | 4 | 14 % | 3 % |
| face | geo | Phase 3.3 | 155 | 1 | 37 % | 4 % |
| yaw | arc | Phase 3.2 | 346 | 2 | 22 % | 9 % |
| yaw | arc | Phase 3.3 | 356 | 2 | 24 % | 6 % |
| yaw | push | Phase 3.2 | 99 | 5 | 22 % | 21 % |
| yaw | push | Phase 3.3 | 87 | 4 | 26 % | 24 % |
| yaw | rise | Phase 3.2 | 14 | 14 | 0 % | 14 % |
| yaw | rise | Phase 3.3 | 25 | 11 | 8 % | 28 % |
| yaw | mem | Phase 3.2 | 202 | 4 | 7 % | 3 % |
| yaw | mem | Phase 3.3 | 184 | 4 | 8 % | 4 % |
| yaw | retry | Phase 3.2 | 37 | 6 | 24 % | 27 % |
| yaw | retry | Phase 3.3 | 29 | 10 | 17 % | 10 % |
| yaw | geo | Phase 3.2 | 10 | 5 | 20 % | 20 % |
| yaw | geo | Phase 3.3 | 29 | 0 | 59 % | 0 % |

### Face-change goals by object shape (thinnest / longest hull extent)

| shape | objects | Phase 3.2 SR | Phase 3.3 SR | paired n |
|---|---|---|---|---|
| flat (< 0.35) | 003_cracker_bo, 071_nine_hole_, Schleich_Afric, Thomas_Friends | 2/30 | 1/30 | 30 |
| intermediate (0.35-0.6) | 008_pudding_bo, 036_wood_block, 073-a_lego_dup, BlackBlack_Nin, Great_Dinos_Tr, Lego_Friends_M | 2/41 | 6/41 | 41 |
| compact (>= 0.6) | 061_foam_brick, 3D_Dollhouse_S, COAST_GUARD_BO, Circo_Fish_Too, Ecoforms_Plant | 4/24 | 4/24 | 24 |

## 2. Development screening (DEVSET_33: 198 trials, scenes disjoint from the benchmark, seen non-matrix grasps), all against b32 = the Phase 3.2 method

Exploratory: many variants were stopped early (records kept, not used for claims); only variants with ≥ 60 paired trials support a statement. Paired = trials valid for both.

| controller | what it changes | records | SR over valid | paired n | ctrl / b32 (%) | Δ pp [95 %] | discordant | McNemar p | face-goal trials: ctrl / b32 |
|---|---|---|---|---|---|---|---|---|---|
| b32 | baseline: Phase 3.2 method (W32 + MPC, retention-risk term), unchanged | 198 | 68/132 = 51.5 % [43.1, 59.9] | — | — | — | — | — | — |
| c1 | commit-through execution: a contact leg that ends while the measured goal error is falling and the object still moves is extended from the measured po | 25 | 9/18 = 50.0 % [29.0, 71.0] | 18 | 50.0 / 55.6 | -5.6 [-16.7, +0.0] | 0 / 1 | 1.000 | 1 / 2 of 7 |
| f1 | fixture affordance proposals (Phase 2.9 drive / brace / slide / pivot samples from the scene boxes) take 25 % of the candidates | 25 | 10/17 = 58.8 % [36.0, 78.4] | 15 | 60.0 / 66.7 | -6.7 [-20.0, +0.0] | 0 / 1 | 1.000 | 1 / 2 of 5 |
| s1 | measured slip guard: in-hand slip > 3 mm or 4 deg within 5 ticks while touching -> back off 3 ticks and re-plan | 21 | 8/15 = 53.3 % [30.1, 75.2] | 15 | 53.3 / 60.0 | -6.7 [-20.0, +0.0] | 0 / 1 | 1.000 | 1 / 1 of 5 |
| w1 | release-aware scoring: W32 rollout continues 20 ticks after the primitive with the tool backing off; cost = goal error at the end of that rollout | 21 | 11/17 = 64.7 % [41.3, 82.7] | 15 | 66.7 / 60.0 | +6.7 [-13.3, +26.8] | 2 / 1 | 1.000 | 1 / 1 of 5 |
| o1 | optimistic ensemble aggregation for goals that need a support-face change (mean of the best 40 % of members instead of the worst 40 %): a tip is a rar | 21 | 8/15 = 53.3 % [30.1, 75.2] | 14 | 57.1 / 57.1 | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 | 0 / 0 of 4 |
| d1 | depth-2 world-model lookahead (6 best first moves x 8 follow-ups incl. fixture affordances) + fixture affordance proposals (25 %) | 21 | 10/16 = 62.5 % [38.6, 81.5] | 14 | 64.3 / 64.3 | +0.0 [-21.4, +21.4] | 1 / 1 | 1.000 | 1 / 1 of 4 |
| t1 | Thompson ranking when stuck: no 5 deg progress in 80 ticks -> rank by one random ensemble member | 22 | 9/16 = 56.2 % [33.2, 76.9] | 16 | 56.2 / 62.5 | -6.2 [-18.8, +0.0] | 0 / 1 | 1.000 | 1 / 2 of 6 |
| k1 | larger proposal search: 48 candidates scored (24), 400 extra proposals for the inverse-kinematics filter (232) | 21 | 7/13 = 53.8 % [29.1, 76.8] | 13 | 53.8 / 61.5 | -7.7 [-30.8, +15.4] | 1 / 2 | 1.000 | 0 / 1 of 4 |
| g1 | stable-face subgoal for two-tip flips: when the goal down direction is > 120 deg from the current one, first tilt onto an intermediate stable hull fac | 6 | 4/4 = 100.0 % [51.0, 100.0] | 4 | 100.0 / 100.0 | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 | 1 / 1 of 1 |
| v1 | closed-loop rotation-following contact (MPC28 servo, off in 3.2): the remaining arc waypoints are recomputed from the measured object pose every 2 tic | 9 | 5/6 = 83.3 % [43.6, 97.0] | 6 | 83.3 / 100.0 | -16.7 [-50.0, +0.0] | 0 / 1 | 1.000 | 0 / 1 of 1 |
| p1 | deeper contact: commanded contact depth along the approach x2 (generator delta_scale 2) | 9 | 6/6 = 100.0 % [61.0, 100.0] | 6 | 100.0 / 100.0 | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 | 1 / 1 of 1 |
| e1 | follow-through (MPC28 extend, off in 3.2): a contact leg that ends with the tool touching and the goal error still falling is extended (<= 3 times) | 9 | 6/6 = 100.0 % [61.0, 100.0] | 6 | 100.0 / 100.0 | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 | 1 / 1 of 1 |
| r1 | longer measured-response retries: a contact that tilted the object and lost it is repeated at 1.6 / 2.4 / 3.2 x its length (arc angle <= 150 deg), up  | 15 | 9/11 = 81.8 % [52.3, 94.9] | 11 | 81.8 / 81.8 | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 | 1 / 1 of 3 |
| m1 | slower sustained pushes: speed caps of contact legs drawn from 0.25 / 0.4 / 0.6 (3.2: 0.4 / 0.6 / 0.9) for sampled and rotation-following contacts | 15 | 7/10 = 70.0 % [39.7, 89.2] | 10 | 70.0 / 80.0 | -10.0 [-30.0, +0.0] | 0 / 1 | 1.000 | 1 / 1 of 3 |
| C1 | combination C1 (face goals + persistence): stable-face subgoal for two-tip flips (g1) + risk-seeking ranking on face-change goals (o2) + longer measur | 33 | 11/21 = 52.4 % [32.4, 71.7] | 20 | 55.0 / 60.0 | -5.0 [-15.0, +0.0] | 0 / 1 | 1.000 | 0 / 0 of 6 |
| C2 | combination C2 = C1 + fixture affordance proposals (f1) + closed-loop rotation-following servo (v1) | 33 | 14/21 = 66.7 % [45.4, 82.8] | 18 | 66.7 / 61.1 | +5.6 [-11.1, +22.2] | 2 / 1 | 1.000 | 0 / 0 of 5 |
| n1 | risk-neutral ranking: expected (member-mean) stage cost, no disagreement penalty (3.2: mean of the worst 40 % of members + 0.15 x disagreement); trace | 42 | 16/31 = 51.6 % [34.8, 68.0] | 28 | 50.0 / 53.6 | -3.6 [-10.7, +0.0] | 0 / 1 | 1.000 | 2 / 3 of 12 |
| n2 | n1 + release-aware terminal cost (rollout continues 15 ticks after the primitive with the tool backing off; cost = error at the end) | 39 | 14/28 = 50.0 % [32.6, 67.4] | 25 | 48.0 / 48.0 | +0.0 [-12.0, +12.0] | 1 / 1 | 1.000 | 0 / 1 of 10 |
| a1 | BUG FIX (flag arc_tip): rotation-following contacts rotate the tool's contact point about the pivot instead of the TCP (old: tool contact point off th | 131 | 44/87 = 50.6 % [40.3, 60.8] | 83 | 49.4 / 48.2 | +1.2 [-4.8, +7.2] | 4 / 3 | 1.000 | 3 / 5 of 34 |
| a2 | a1 + closed-loop arc servo after first touch (v1) + follow-through with the tip-correct arc (e1) | 95 | 29/59 = 49.2 % [36.8, 61.6] | 56 | 46.4 / 48.2 | -1.8 [-12.5, +8.9] | 4 / 5 | 1.000 | 2 / 3 of 23 |
| F1 | fixture-exploiting combination: a2 (arc fix + servo + follow-through) + fixture affordance proposals (25 %) + depth-2 world-model lookahead (4 x 6, fa | 28 | 1/22 = 4.5 % [0.8, 21.8] | 19 | 5.3 / 15.8 | -10.5 [-26.3, +0.0] | 0 / 2 | 0.500 | 1 / 3 of 19 |
| F2 | F1 + risk-neutral ranking on face-change goals (member mean, no disagreement penalty) | 30 | 3/22 = 13.6 % [4.7, 33.3] | 19 | 10.5 / 15.8 | -5.3 [-15.8, +0.0] | 0 / 1 | 1.000 | 2 / 3 of 19 |

## 3. World-model checks (play validation windows, free-running)

| model | all h1 | all h10 | contact h1 | contact h10 (object rotation ° / position cm) |
|---|---|---|---|---|
| W32 (Phase 3.2, width 512) | 0.91 / 0.11 | 6.10 / 0.71 | 1.86 / 0.20 | 8.67 / 1.10 |
| W33L (width 1024, same data) | 0.92 / 0.10 | 6.05 / 0.67 | 1.81 / 0.19 | 8.70 / 1.04 |
| W33e (tip windows sampled 20x) | 1.08 / 0.13 | 6.52 / 0.85 | 1.99 / 0.22 | 9.82 / 1.40 |

