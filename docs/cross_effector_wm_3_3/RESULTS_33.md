# Phase 3.3 results — free exploration toward 80 % with physically grasped tools

Updated 2026-11-09 00:24 CET. **Status: PARTIAL.** Built by `scripts/v33/page33.py` from the records on disk (commit 60c2777). Plan: `PLAN_33.md`; log: `RUN_LOG_33.md`; report: `REPORT_33.md`.

## 2. Development screening (DEVSET_33: 198 trials, scenes disjoint from the benchmark, seen non-matrix grasps), all against b32 = the Phase 3.2 method

Exploratory: many variants were stopped early (records kept, not used for claims); only variants with ≥ 60 paired trials support a statement. Paired = trials valid for both.

| controller | what it changes | records | SR over valid | paired n | ctrl / b32 (%) | Δ pp [95 %] | discordant | McNemar p | face-goal trials: ctrl / b32 |
|---|---|---|---|---|---|---|---|---|---|
| b32 | baseline: Phase 3.2 method (W32 + MPC, retention-risk term), unchanged | 124 | 41/81 = 50.6 % [40.0, 61.2] | — | — | — | — | — | — |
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
| a1 | BUG FIX (flag arc_tip): rotation-following contacts rotate the tool's contact point about the pivot instead of the TCP (old: tool contact point off th | 50 | 18/33 = 54.5 % [38.0, 70.2] | 31 | 51.6 / 48.4 | +3.2 [-6.5, +12.9] | 2 / 1 | 1.000 | 1 / 2 of 11 |
| a2 | a1 + closed-loop arc servo after first touch (v1) + follow-through with the tip-correct arc (e1) | 48 | 18/33 = 54.5 % [38.0, 70.2] | 31 | 51.6 / 48.4 | +3.2 [-9.7, +16.1] | 3 / 2 | 1.000 | 1 / 1 of 10 |
| F1 | fixture-exploiting combination: a2 (arc fix + servo + follow-through) + fixture affordance proposals (25 %) + depth-2 world-model lookahead (4 x 6, fa | 0 | — | — | — | — | — | — | 0 / 0 of 0 |
| F2 | F1 + risk-neutral ranking on face-change goals (member mean, no disagreement penalty) | 0 | — | — | — | — | — | — | 0 / 0 of 0 |

## 3. World-model checks (play validation windows, free-running)

| model | all h1 | all h10 | contact h1 | contact h10 (object rotation ° / position cm) |
|---|---|---|---|---|
| W32 (Phase 3.2, width 512) | 0.91 / 0.11 | 6.10 / 0.71 | 1.86 / 0.20 | 8.67 / 1.10 |
| W33L (width 1024, same data) | 0.92 / 0.10 | 6.05 / 0.67 | 1.81 / 0.19 | 8.70 / 1.04 |

