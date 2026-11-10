# Phase 3.4 results (generated 2026-11-10 08:36 CET, commit 63acf93, scripts/v34/analyze34.py)

End-to-end success = sustained goal (30° / 3 cm, 3 settled ticks) AND tool retained, over requested eligible task scenes; acquisition / transport failures, drops, object loss, timeouts and workspace stops are failures. Inner controller for every configuration: a1 (Phase 3.3).

## Table 1 — configuration catalog, screening and provenance

| tool | grasp | family · exposed end | family in W32 play data | screening worst transport slip (mm / deg) | acquisition + transport in Phase 3.3 records |
|---|---|---|---|---|---|
| screwdriver | 127 (a) | T-handle · conventional end | yes | 0.43 / 0.15 | 12/12 |
| screwdriver | 014 (b) | T-mid · both ends | yes | 0.12 / 0.17 | 12/12 |
| hammer | 123 (a) | T-handle · conventional end | yes | 0.56 / 0.41 | 11/12 |
| hammer | 068 (b) | T-mid · both ends | yes | 0.49 / 0.21 | 12/12 |
| spatula | 087 (a) | T-handle · conventional end | yes | 0.30 / 0.08 | 12/12 |
| spatula | 009 (b) | T-mid · both ends | no (held-out family in Phase 3.2) | 0.23 / 0.11 | 6/12 |
| mug | 037 (a) | A-handle · conventional tip | yes | 0.66 / 0.50 | 12/12 |
| mug | 012 (b) | T-handle · conventional end | no (held-out family in Phase 3.2) | 0.89 / 0.91 | 12/12 |

Fixture options: none; wall +x (far side); wall −y. Admissible walls (geometry only, before outcomes): dev +x 25/32, −y 23/32; test +x 143/192, −y 143/192 (rejections: wall_px:goal_clearance 51, wall_my:goal_clearance 56, wall_px:corridor 5, wall_my:corridor 2).
Tasks: dev 32 (pos 8, yaw 8, face 8, pose_yaw 8), test 192 in blocks {'-': 32, 'A': 96, 'B': 96} (pos 48, yaw 48, face 48, pose_yaw 32, pose_face 16); thin-box-upright exclusions 0. Objects (all in W32 play, so new scenes test task generalisation only): 036_wood_block, 061_foam_brick, 073-a_lego_duplo, BlackBlack_Nintendo_3DSXL, Schleich_African_Black_Rhino, COAST_GUARD_BOAT, Ecoforms_Plant_Container_QP_Turquoise, Great_Dinos_Triceratops_Toy.
World model W32: 12415 play episodes, 619059 ticks, 15 objects × 17 tools; no Phase 3.4 data used for training.

## Dev crossed matrix (pilot)

Records 640 / 640 admissible (task, configuration) episodes; complete task rows 32 / 32 (eligible dev tasks; 0 ineligible by the robot-free settle check).

### Success per configuration (complete dev rows; an inadmissible wall falls back to no fixture)

| configuration | success | rate [95 %] | admissible as listed |
|---|---|---|---|
| screwdriver|014|wall_my | 19/32 = 59.4 % | [42.3, 74.5] | 23/32 |
| screwdriver|127|wall_px | 18/32 = 56.2 % | [39.3, 71.8] | 25/32 |
| screwdriver|127|wall_my | 18/32 = 56.2 % | [39.3, 71.8] | 23/32 |
| screwdriver|014|none | 18/32 = 56.2 % | [39.3, 71.8] | 32/32 |
| hammer|123|none | 18/32 = 56.2 % | [39.3, 71.8] | 32/32 |
| hammer|068|none | 18/32 = 56.2 % | [39.3, 71.8] | 32/32 |
| spatula|087|none | 18/32 = 56.2 % | [39.3, 71.8] | 32/32 |
| spatula|087|wall_px | 18/32 = 56.2 % | [39.3, 71.8] | 25/32 |
| spatula|087|wall_my | 18/32 = 56.2 % | [39.3, 71.8] | 23/32 |
| spatula|009|none | 18/32 = 56.2 % | [39.3, 71.8] | 32/32 |
| mug|037|none | 18/32 = 56.2 % | [39.3, 71.8] | 32/32 |
| mug|012|none | 18/32 = 56.2 % | [39.3, 71.8] | 32/32 |
| screwdriver|127|none | 17/32 = 53.1 % | [36.4, 69.1] | 32/32 |
| hammer|068|wall_my | 17/32 = 53.1 % | [36.4, 69.1] | 23/32 |
| mug|037|wall_my | 17/32 = 53.1 % | [36.4, 69.1] | 23/32 |
| screwdriver|014|wall_px | 16/32 = 50.0 % | [33.6, 66.4] | 25/32 |
| hammer|068|wall_px | 16/32 = 50.0 % | [33.6, 66.4] | 25/32 |
| spatula|009|wall_px | 16/32 = 50.0 % | [33.6, 66.4] | 25/32 |
| hammer|123|wall_px | 15/32 = 46.9 % | [30.9, 63.6] | 25/32 |
| hammer|123|wall_my | 15/32 = 46.9 % | [30.9, 63.6] | 23/32 |
| spatula|009|wall_my | 14/32 = 43.8 % | [28.2, 60.7] | 23/32 |
| mug|037|wall_px | 13/32 = 40.6 % | [25.5, 57.7] | 25/32 |
| mug|012|wall_my | 13/32 = 40.6 % | [25.5, 57.7] | 23/32 |
| mug|012|wall_px | 12/32 = 37.5 % | [22.9, 54.7] | 25/32 |

### Marginals (mean over the other two choices, complete rows)

| choice | success rate |
|---|---|
| tool screwdriver | 55.2 % |
| tool hammer | 51.6 % |
| tool spatula | 53.1 % |
| tool mug | 47.4 % |
| grasp slot a (127, 123, 087, 037) | 52.9 % |
| grasp slot b (014, 068, 009, 012) | 50.8 % |
| fixture none (tasks where admissible: 32) | 55.9 % |
| fixture wall_px (tasks where admissible: 25) | 43.5 % |
| fixture wall_my (tasks where admissible: 23) | 46.2 % |

**What explains the outcome?** Over the 640 executed dev cells (success 0/1), a task-only model explains 57 % of the variance, a configuration-only model 3 %, both together 60 %; the remaining 40 % is task × configuration interaction plus run-to-run randomness (the seed-1 replicate separates the two).

### Fixture effect on dev (paired: same task, same tool and grasp)

| comparison | pairs | success with wall | success without | Δ pp [95 %] | McNemar p | drops with / without | fixture-object contact in wall episodes |
|---|---|---|---|---|---|---|---|
| wall_px vs none | 200 | 43.5 % | 53.0 % | -9.5 [-15.5, -3.5] | 0.005 | 37 / 6 | 137/200 episodes |
| wall_my vs none | 184 | 46.2 % | 52.7 % | -6.5 [-13.6, +0.5] | 0.081 | 30 / 6 | 101/184 episodes |

### Best tool and grasp per object and per task type in hindsight (dev; successes over tasks × 3 fixture options)

| group | n tasks | screwdriver :127 | screwdriver :014 | hammer :123 | hammer :068 | spatula :087 | spatula :009 | mug :037 | mug :012 | best |
|---|---|---|---|---|---|---|---|---|---|---|
| object: 036_wood_block | 4 | 50 % | 50 % | 67 % | 58 % | 58 % | 42 % | 42 % | 50 % | hammer :123 |
| object: 061_foam_brick | 4 | 50 % | 58 % | 67 % | 50 % | 75 % | 58 % | 58 % | 42 % | spatula :087 |
| object: 073-a_lego_duplo | 4 | 67 % | 50 % | 42 % | 42 % | 33 % | 58 % | 42 % | 8 % | screwdriver :127 |
| object: BlackBlack_Nintendo_3DSXL | 4 | 33 % | 25 % | 8 % | 17 % | 25 % | 17 % | 33 % | 17 % | screwdriver :127, mug :037 |
| object: COAST_GUARD_BOAT | 4 | 58 % | 42 % | 50 % | 50 % | 50 % | 33 % | 42 % | 42 % | screwdriver :127 |
| object: Ecoforms_Plant_Container_Q | 4 | 58 % | 50 % | 25 % | 50 % | 50 % | 58 % | 67 % | 50 % | mug :037 |
| object: Great_Dinos_Triceratops_To | 4 | 83 % | 92 % | 92 % | 83 % | 83 % | 92 % | 75 % | 75 % | screwdriver :014, hammer :123, spatula :009 |
| object: Schleich_African_Black_Rhi | 4 | 42 % | 75 % | 50 % | 75 % | 75 % | 42 % | 42 % | 75 % | screwdriver :014, hammer :068, spatula :087, mug :012 |
| stratum: pos | 8 | 100 % | 96 % | 62 % | 88 % | 96 % | 88 % | 79 % | 71 % | screwdriver :127 |
| stratum: yaw | 8 | 79 % | 79 % | 79 % | 71 % | 75 % | 67 % | 79 % | 67 % | screwdriver :127, screwdriver :014, hammer :123, mug :037 |
| stratum: face | 8 | 17 % | 17 % | 21 % | 17 % | 21 % | 29 % | 17 % | 8 % | spatula :009 |
| stratum: pose_yaw | 8 | 25 % | 29 % | 38 % | 38 % | 33 % | 17 % | 25 % | 33 % | hammer :123, hammer :068 |

### Selection opportunity, execution ceiling, ranking quality

* Hindsight oracle (any configuration succeeds; optimistic, chosen and scored on the same single-seed runs): 28/32 = 87.5 %.
* Best single configuration in hindsight (screwdriver|014|wall_my, in-sample): 19/32 = 59.4 %; mean configuration (= random expectation): 51.8 %.
* Execution ceiling: 4 / 32 tasks where no configuration succeeds; 1 tasks where every configuration succeeds; informative tasks (mixed outcomes): 27.

| stratum | tasks | oracle | best fixed (in-sample) | mean configuration |
|---|---|---|---|---|
| face | 8 | 75 % | 25 % | 18 % |
| pos | 8 | 100 % | 100 % | 85 % |
| pose_yaw | 8 | 75 % | 38 % | 30 % |
| yaw | 8 | 100 % | 75 % | 74 % |

**Ranking quality of the outer score variants on dev** (within-task AUC over admissible configurations; top-1 = success of the configuration each variant ranks first, by lookup in the crossed matrix).

| variant | tasks scored | within-task AUC (mean over informative tasks) | pair-weighted AUC | top-1 success | top-1 on informative tasks |
|---|---|---|---|---|---|
| J0 (reps 0) | 32 | 0.576 (27 tasks) | 0.547 | 19/32 = 59.4 % | 18/27 = 66.7 % |
| J1 (reps 0) | 32 | 0.561 (27 tasks) | 0.535 | 19/32 = 59.4 % | 18/27 = 66.7 % |
| Jmin (reps 0) | 32 | 0.561 (27 tasks) | 0.541 | 17/32 = 53.1 % | 16/27 = 59.3 % |
| J2 (reps 0) | 32 | 0.595 (27 tasks) | 0.555 | 17/32 = 53.1 % | 16/27 = 59.3 % |
| J2m (reps 0) | 32 | 0.585 (27 tasks) | 0.539 | 17/32 = 53.1 % | 16/27 = 59.3 % |
| J0+a (reps 0) | 32 | 0.595 (27 tasks) | 0.560 | 19/32 = 59.4 % | 18/27 = 66.7 % |
| J1+a (reps 0) | 32 | 0.581 (27 tasks) | 0.551 | 19/32 = 59.4 % | 18/27 = 66.7 % |
| Jmin+a (reps 0) | 32 | 0.580 (27 tasks) | 0.548 | 17/32 = 53.1 % | 16/27 = 59.3 % |
| J2+a (reps 0) | 32 | 0.631 (27 tasks) | 0.580 | 18/32 = 56.2 % | 17/27 = 63.0 % |
| J2m+a (reps 0) | 32 | 0.621 (27 tasks) | 0.565 | 17/32 = 53.1 % | 16/27 = 59.3 % |
| J1+ar (reps 0) | 32 | 0.587 (27 tasks) | 0.558 | 19/32 = 59.4 % | 18/27 = 66.7 % |
| J2+ar (reps 0) | 32 | 0.632 (27 tasks) | 0.583 | 16/32 = 50.0 % | 15/27 = 55.6 % |
| R+a (reps 0) | 32 | 0.559 (27 tasks) | 0.546 | 15/32 = 46.9 % | 14/27 = 51.9 % |

**Ranking quality vs imagined horizon** (score files of the 4-decision imagined closed loop; same complete dev rows):

| score | tasks | within-task AUC | pair-weighted AUC | top-1 success |
|---|---|---|---|---|
| H1 | 7 | 0.516 (7 informative) | 0.454 | 1/7 = 14.3 % |
| H2 | 7 | 0.473 (7 informative) | 0.459 | 2/7 = 28.6 % |
| H3 | 7 | 0.508 (7 informative) | 0.476 | 2/7 = 28.6 % |
| H4 | 7 | 0.511 (7 informative) | 0.472 | 2/7 = 28.6 % |
| J4 | 7 | 0.553 (7 informative) | 0.503 | 2/7 = 28.6 % |
| J4best | 7 | 0.492 (7 informative) | 0.452 | 2/7 = 28.6 % |
| J4+a | 7 | 0.591 (7 informative) | 0.531 | 2/7 = 28.6 % |
| H1+a | 7 | 0.569 (7 informative) | 0.492 | 2/7 = 28.6 % |

**First-step diagnostic** (599 dev episodes with both an imagined and an executed first decision): the imagined first decision uses the same proposal type as the executed one in 591/599; within a task, W32's predicted progress of the first primitive vs the realized progress of the executed first intention: mean Spearman ρ = 0.27 over 31 tasks (predicted 0.99 vs realized 0.55 tolerance units on average); realized first-step progress vs end-to-end success: mean ρ = 0.17 over 27 informative tasks.

Reach fraction alone (geometry ingredient) as a ranker: within-task AUC 0.402 (27 tasks), pair-weighted 0.406.

Outcome taxonomy over all complete-row dev episodes: success 315, timeout 153, drop 75, cube_lost 42, invalid_start 27, tcp_out_of_workspace 21, acquisition_failed 7.

### Repeatability: seed-1 replicate (192 (task, configuration) pairs, no-fixture configurations, face / joint-pose / yaw dev tasks)

* Same outcome on both seeds: 85.9 % (Cohen's κ 0.71); success rate seed 0 43.2 % vs seed 1 42.7 %; P(success on seed 1 | success on seed 0) = 83.1 %, P(success on seed 1 | failure on seed 0) = 11.9 %.
* Honest oracle over these 24 tasks and the 8 no-fixture configurations: choosing a configuration that succeeded on seed 0 and running it again on seed 1 succeeds in 41.7 % (vs 66.7 % in hindsight on seed 0); the best single configuration on seed 0 (hammer|123|none) succeeds in 45.8 % on seed 1.

| configurations succeeding on seed 0 (of 8) | tasks | P(success on seed 1 · success on seed 0) | P(success on seed 1 · failure on seed 0) |
|---|---|---|---|
| 0 | 8 | – | 3 % (2/64) |
| 1–2 | 3 | 25 % (1/4) | 5 % (1/20) |
| 3–5 | 5 | 61 % (11/18) | 32 % (7/22) |
| 6–8 | 8 | 93 % (57/61) | 100 % (3/3) |

Rare successes (tasks where only 1–2 of 8 configurations succeed) mostly do not repeat: the per-task selection opportunity visible in hindsight is largely run-to-run randomness on hard tasks, while on easy tasks every configuration succeeds.

## Test comparison (selection file selections_main.json, score variant J2+ar, reps [0])

Status: primary selectors complete on 192 / 192 eligible tasks; all selectors complete on 96 block-A tasks; 0 of 950 declared episodes pending; ineligible (robot-free settle drift) 0. Universal fixed configuration (dev-chosen): **screwdriver|014|wall_my** (dev success 59.4 %, in-sample). Reference grasps: screwdriver 127, hammer 068, spatula 087, mug 037.

**Primary comparison (H1, H2) on all 192 tasks with the primary selectors complete (blocks A + B):**

| selector | end-to-end success [95 %] | vs universal fixed: Δ pp [task bootstrap] [object-clustered] | discordant (+/−) | McNemar p |
|---|---|---|---|---|
| Universal fixed configuration (dev-chosen) (`fixed`) | 109/192 = 56.8 % [49.7, 63.6] | +0.0 [+0.0, +0.0] [+0.0, +0.0] | 0 / 0 | 1.000 |
| Random feasible configuration (`random`) | 102/192 = 53.1 % [46.1, 60.1] | -3.6 [-10.4, +3.1] [-8.3, +1.0] | 19 / 26 | 0.371 |
| Geometry / screening selector (no learned dynamics) (`geo`) | 106/192 = 55.2 % [48.1, 62.1] | -1.6 [-6.8, +3.6] [-5.7, +2.1] | 13 / 16 | 0.711 |
| WM selects tool + grasp + fixture (ours) (`wm_TGF`) | 107/192 = 55.7 % [48.7, 62.6] | -1.0 [-7.8, +5.7] [-6.8, +4.7] | 20 / 22 | 0.878 |

* **H1** WM TGF vs universal fixed: -1.0 pp, McNemar p 0.878, Holm-adjusted 1.000.
* **H2** WM TGF vs geometry/screening: +0.5 pp [-6.2, +7.3] (object-clustered [-4.2, +5.2]), discordant 23/22, McNemar p 1.000, Holm-adjusted 1.000.

### All selectors on block A (96 tasks complete)

| selector | end-to-end success [95 %] | vs universal fixed: Δ pp [task bootstrap] [object-clustered] | discordant (+/−) | McNemar p |
|---|---|---|---|---|
| Universal fixed configuration (dev-chosen) (`fixed`) | 56/96 = 58.3 % [48.3, 67.7] | +0.0 [+0.0, +0.0] [+0.0, +0.0] | 0 / 0 | 1.000 |
| Object-specific fixed configuration (dev-chosen) (`objfix`) | 48/96 = 50.0 % [40.2, 59.8] | -8.3 [-16.7, +0.0] [-14.6, -3.1] | 4 / 12 | 0.077 |
| Task-type-specific fixed configuration (dev-chosen) (`stratfix`) | 45/96 = 46.9 % [37.2, 56.8] | -11.5 [-20.8, -2.1] [-17.7, -4.2] | 5 / 16 | 0.027 |
| Universal configuration chosen by the WM (mean predicted score over dev tasks, no outcomes) (`wm_univ`) | 63/96 = 65.6 % [55.7, 74.4] | +7.3 [-1.0, +15.6] [+0.0, +14.6] | 12 / 5 | 0.143 |
| Object-specific configuration chosen by the WM (mean predicted score over the object's dev tasks) (`wm_objfix`) | 53/96 = 55.2 % [45.3, 64.8] | -3.1 [-11.5, +6.2] [-9.4, +4.2] | 8 / 11 | 0.648 |
| Random feasible configuration (`random`) | 52/96 = 54.2 % [44.2, 63.8] | -4.2 [-12.5, +4.2] [-14.6, +5.2] | 7 / 11 | 0.481 |
| Geometry / screening selector (no learned dynamics) (`geo`) | 53/96 = 55.2 % [45.3, 64.8] | -3.1 [-11.5, +5.2] [-8.3, +2.1] | 7 / 10 | 0.629 |
| WM sequential tool → grasp → fixture (`seq`) | 53/96 = 55.2 % [45.3, 64.8] | -3.1 [-11.5, +5.2] [-13.6, +6.2] | 7 / 10 | 0.629 |
| WM selects tool (`wm_T`) | 47/96 = 49.0 % [39.2, 58.8] | -9.4 [-18.8, +0.0] [-18.8, +0.0] | 7 / 16 | 0.093 |
| WM selects grasp (`wm_G`) | 48/96 = 50.0 % [40.2, 59.8] | -8.3 [-14.6, -2.1] [-16.7, -2.1] | 1 / 9 | 0.021 |
| WM selects fixture (`wm_F`) | 60/96 = 62.5 % [52.5, 71.5] | +4.2 [-2.1, +10.4] [-3.1, +11.5] | 7 / 3 | 0.344 |
| WM selects tool + grasp (`wm_TG`) | 47/96 = 49.0 % [39.2, 58.8] | -9.4 [-17.7, -2.1] [-16.7, -3.1] | 3 / 12 | 0.035 |
| WM selects tool + fixture (`wm_TF`) | 57/96 = 59.4 % [49.4, 68.7] | +1.0 [-8.3, +10.4] [-8.3, +10.4] | 10 / 9 | 1.000 |
| WM selects grasp + fixture (`wm_GF`) | 54/96 = 56.2 % [46.3, 65.7] | -2.1 [-9.4, +5.2] [-8.3, +4.2] | 5 / 7 | 0.774 |
| WM selects tool + grasp + fixture (ours) (`wm_TGF`) | 55/96 = 57.3 % [47.3, 66.7] | -1.0 [-10.4, +7.3] [-10.4, +8.3] | 8 / 9 | 1.000 |

**Eight-arm decomposition** (WM selection inside nested candidate sets around the universal fixed configuration):

| arm | success | gain over fixed (pp) |
|---|---|---|
| fixed | 56/96 = 58.3 % | +0.0 |
| wm_T | 47/96 = 49.0 % | -9.4 |
| wm_G | 48/96 = 50.0 % | -8.3 |
| wm_F | 60/96 = 62.5 % | +4.2 |
| wm_TG | 47/96 = 49.0 % | -9.4 |
| wm_TF | 57/96 = 59.4 % | +1.0 |
| wm_GF | 54/96 = 56.2 % | -2.1 |
| wm_TGF | 55/96 = 57.3 % | -1.0 |

* Interaction I_TG = S_TG − S_T − S_G + S_fixed = +8.3 pp [-0.0, +16.7] (exploratory).
* Interaction I_TF = S_TF − S_T − S_F + S_fixed = +6.3 pp [-4.2, +16.7] (exploratory).
* Interaction I_GF = S_GF − S_G − S_F + S_fixed = +2.1 pp [-5.2, +8.3] (exploratory).

| stratum | n | fixed | objfix | stratfix | wm_univ | wm_objfix | random | geo | seq | wm_T | wm_G | wm_F | wm_TG | wm_TF | wm_GF | wm_TGF |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pos | 24 | 100 % | 92 % | 100 % | 100 % | 88 % | 92 % | 88 % | 88 % | 92 % | 96 % | 100 % | 92 % | 92 % | 100 % | 100 % |
| yaw | 24 | 83 % | 71 % | 62 % | 83 % | 71 % | 75 % | 83 % | 79 % | 62 % | 75 % | 83 % | 67 % | 83 % | 83 % | 75 % |
| face | 24 | 21 % | 8 % | 8 % | 42 % | 29 % | 29 % | 17 % | 25 % | 17 % | 17 % | 25 % | 12 % | 25 % | 17 % | 21 % |
| pose_yaw | 16 | 25 % | 25 % | 25 % | 56 % | 44 % | 25 % | 38 % | 31 % | 31 % | 12 % | 44 % | 31 % | 50 % | 25 % | 44 % |
| pose_face | 8 | 38 % | 38 % | 0 % | 0 % | 12 % | 12 % | 25 % | 25 % | 12 % | 12 % | 38 % | 12 % | 12 % | 25 % | 12 % |

| object | n | fixed | objfix | stratfix | wm_univ | wm_objfix | random | geo | seq | wm_T | wm_G | wm_F | wm_TG | wm_TF | wm_GF | wm_TGF |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 036_wood_block | 12 | 58 % | 33 % | 42 % | 75 % | 50 % | 25 % | 50 % | 42 % | 33 % | 25 % | 58 % | 33 % | 42 % | 50 % | 50 % |
| 061_foam_brick | 12 | 67 % | 58 % | 50 % | 67 % | 67 % | 67 % | 75 % | 75 % | 67 % | 58 % | 83 % | 58 % | 83 % | 75 % | 83 % |
| 073-a_lego_duplo | 12 | 50 % | 50 % | 33 % | 58 % | 58 % | 58 % | 42 % | 50 % | 42 % | 50 % | 50 % | 50 % | 50 % | 50 % | 42 % |
| BlackBlack_Nintendo_3DSXL | 12 | 58 % | 50 % | 50 % | 58 % | 50 % | 58 % | 50 % | 58 % | 50 % | 42 % | 58 % | 50 % | 58 % | 50 % | 58 % |
| COAST_GUARD_BOAT | 12 | 58 % | 42 % | 50 % | 58 % | 42 % | 58 % | 58 % | 25 % | 33 % | 58 % | 50 % | 33 % | 42 % | 50 % | 42 % |
| Ecoforms_Plant_Container_QP_ | 12 | 50 % | 42 % | 42 % | 75 % | 42 % | 42 % | 50 % | 58 % | 50 % | 50 % | 58 % | 50 % | 75 % | 58 % | 75 % |
| Great_Dinos_Triceratops_Toy | 12 | 58 % | 58 % | 67 % | 75 % | 75 % | 75 % | 67 % | 75 % | 75 % | 58 % | 83 % | 58 % | 58 % | 67 % | 58 % |
| Schleich_African_Black_Rhino | 12 | 67 % | 67 % | 42 % | 58 % | 58 % | 50 % | 50 % | 58 % | 42 % | 58 % | 58 % | 58 % | 67 % | 50 % | 50 % |
| macro-average over objects | 8 | 58.3 % | 50.0 % | 46.9 % | 65.6 % | 55.2 % | 54.2 % | 55.2 % | 55.2 % | 49.0 % | 50.0 % | 62.5 % | 49.0 % | 59.4 % | 56.2 % | 57.3 % |

**Ranking on test** (frozen score J2+ar, within-task over the 2–12 configurations executed per block-A task): mean AUC 0.567 over 50 tasks with mixed outcomes, pair-weighted 0.573.

| selector | success | timeout | drop | object lost | acquisition fail | transport drop | workspace | invalid start | other |
|---|---|---|---|---|---|---|---|---|---|
| fixed | 56 | 17 | 7 | 12 | 0 | 0 | 2 | 2 | 0 |
| objfix | 48 | 25 | 9 | 7 | 0 | 1 | 3 | 3 | 0 |
| stratfix | 45 | 21 | 10 | 0 | 13 | 0 | 0 | 7 | 0 |
| wm_univ | 63 | 16 | 1 | 8 | 0 | 0 | 4 | 4 | 0 |
| wm_objfix | 53 | 12 | 13 | 10 | 0 | 0 | 6 | 2 | 0 |
| random | 52 | 17 | 6 | 8 | 5 | 0 | 3 | 5 | 0 |
| geo | 53 | 21 | 6 | 9 | 0 | 0 | 2 | 5 | 0 |
| seq | 53 | 27 | 7 | 4 | 1 | 0 | 0 | 4 | 0 |
| wm_T | 47 | 31 | 7 | 4 | 1 | 0 | 2 | 4 | 0 |
| wm_G | 48 | 21 | 5 | 14 | 0 | 0 | 5 | 3 | 0 |
| wm_F | 60 | 14 | 4 | 11 | 0 | 0 | 3 | 4 | 0 |
| wm_TG | 47 | 24 | 9 | 9 | 2 | 0 | 3 | 2 | 0 |
| wm_TF | 57 | 21 | 6 | 5 | 0 | 0 | 2 | 5 | 0 |
| wm_GF | 54 | 14 | 5 | 14 | 0 | 0 | 2 | 7 | 0 |
| wm_TGF | 55 | 18 | 6 | 9 | 0 | 0 | 3 | 5 | 0 |

**What the WM TGF selector chose** (counts over complete tasks):

| object | tools chosen | grasps chosen | fixtures chosen |
|---|---|---|---|
| 036_wood_block | screwdriver 5, spatula 3, mug 2, hammer 2 | 014 3, 087 3, 127 2, 037 2, 068 2 | none 7, wall_my 3, wall_px 2 |
| 061_foam_brick | screwdriver 5, mug 3, hammer 2, spatula 2 | 014 3, 127 2, 068 2, 087 2, 037 2, 012 1 | none 9, wall_px 2, wall_my 1 |
| 073-a_lego_duplo | screwdriver 9, mug 2, spatula 1 | 014 8, 037 2, 127 1, 087 1 | none 10, wall_my 1, wall_px 1 |
| BlackBlack_Nintendo_3DSXL | screwdriver 4, mug 4, spatula 2, hammer 2 | 037 4, 127 2, 014 2, 087 2, 123 1, 068 1 | none 10, wall_my 1, wall_px 1 |
| COAST_GUARD_BOAT | screwdriver 6, spatula 3, mug 2, hammer 1 | 014 4, 012 2, 127 2, 009 2, 068 1, 087 1 | none 9, wall_px 2, wall_my 1 |
| Ecoforms_Plant_Container_QP_ | screwdriver 6, mug 5, hammer 1 | 037 5, 014 3, 127 3, 068 1 | none 9, wall_my 2, wall_px 1 |
| Great_Dinos_Triceratops_Toy | mug 5, screwdriver 3, hammer 2, spatula 2 | 037 5, 014 2, 087 2, 127 1, 123 1, 068 1 | none 9, wall_px 2, wall_my 1 |
| Schleich_African_Black_Rhino | screwdriver 8, mug 4 | 014 6, 037 4, 127 2 | none 6, wall_px 4, wall_my 2 |

**Compute.** WM selection: 421 s per task on one CPU core (median 423 s; 19.9 configurations; 20.9 s per configuration for two imagined controller decisions, each = proposal generation + IK walk + W32 rollouts of ≈ 24 proposals × 5 members + the re-roll with release tail; 16 parallel jobs share 16 cores, so single-job times are ≈ 2–3× the uncontended ones). Execution: 130 s wall per episode (acquisition + transport + ≤ 600 actions). Fixed, random and lookup selectors cost no model evaluation; the geometry selector reuses the reach count of the scorer's IK walk.

## Post-hoc follow-up on block B (exploratory; declared 06:11 after block A, before any of these episodes ran)

Block-A observations re-tested on the 96 block-B tasks (not used to form them), frozen selections:

| selector | block-B success | vs universal fixed Δ pp [task bootstrap] | discordant (+/−) | McNemar p |
|---|---|---|---|---|
| Universal fixed configuration (dev-chosen) (`fixed`) | 53/96 = 55.2 % [45.3, 64.8] | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 |
| Universal configuration chosen by the WM (mean predicted score over dev tasks, no outcomes) (`wm_univ`) | 63/96 = 65.6 % [55.7, 74.4] | +10.4 [+1.0, +19.8] | 16 / 6 | 0.052 |
| WM selects fixture (`wm_F`) | 58/96 = 60.4 % [50.4, 69.6] | +5.2 [-4.2, +14.6] | 13 / 8 | 0.383 |
| WM selects tool + grasp + fixture (ours) (`wm_TGF`) | 52/96 = 54.2 % [44.2, 63.8] | -1.0 [-10.4, +9.4] | 12 / 13 | 1.000 |

* Blocks A + B (192 tasks; A generated the hypothesis, so this pooled value is descriptive): `wm_univ` 126/192 = 65.6 % vs fixed 109/192 = 56.8 %, +8.9 pp [+2.6, +15.1], p 0.009.
* Blocks A + B (192 tasks; A generated the hypothesis, so this pooled value is descriptive): `wm_F` 118/192 = 61.5 % vs fixed 109/192 = 56.8 %, +4.7 pp [-1.0, +10.4], p 0.150.

## Confirmatory test on new tasks (block C, declared 07:27 before any of its episodes)

Hypothesis: WM-average universal configuration (mug :037, no wall) > dev-outcome universal configuration (screwdriver :014 + wall -y); two-sided exact McNemar, alpha 0.05, single test. Tasks complete: 96 / 96.

| configuration | block-C success [95 %] |
|---|---|
| dev-outcome universal: screwdriver :014 + wall −y | 57/96 = 59.4 % [49.4, 68.7] |
| WM-average universal: mug :037, no wall | 61/96 = 63.5 % [53.6, 72.5] |
| screwdriver :014, no wall (secondary) | 63/96 = 65.6 % [55.7, 74.4] |

* **Confirmatory test:** WM-average universal − dev-outcome universal = +4.2 pp [-5.2, +13.5] (object-clustered [-5.2, +13.5]), discordant 13 / 9, exact McNemar p 0.523.
* Decomposition (secondary): removing the wall from the dev-outcome configuration +6.2 pp [-2.1, +14.6] (p 0.210); mug :037 vs screwdriver :014, both without a wall, -2.1 pp [-9.4, +5.2] (p 0.774).

## Independent crossed matrix on test tasks (exploratory diagnostic, declared 06:14)

24 / 24 test tasks complete with every admissible configuration (block-A tasks; per object the first (by id) yaw, face, and pose_yaw (even objects) / pose_face (odd objects) task; every admissible configuration).

* Hindsight oracle 79.2 %, average configuration 32.5 %, no configuration succeeds on 5 tasks; on these tasks: universal fixed 45.8 %, WM TGF 45.8 %, geometry 41.7 %, random 41.7 %, WM-chosen universal 45.8 %.
* Ranking of ALL admissible configurations by the frozen score: within-task AUC 0.654 over 19 informative tasks (pair-weighted 0.620).
* Outcome variance: task 40 %, configuration 5 %, both 46 % (dev: 57 / 3 / 60 %).

## Offline diagnostic: a success model trained on development outcomes (exploratory, post-hoc)

L2 logistic models trained on the 640 dev + 192 replicate episodes, ranking the executed block-A test configurations (same within-task AUC protocol): configuration + task-type prior 0.630 (pair-weighted 0.619), world-model imagined features 0.566 (0.569), both 0.565 (0.553), frozen world-model score 0.567 (0.573); 50 informative tasks. On this selection-biased subset the outcome prior ranked best; none is strong. Computed after the test outcomes were known, on the test configurations the selectors happened to execute: descriptive only.
On the independent crossed test subset (every configuration executed, so no selection bias; 24 tasks, 19 informative): prior model AUC 0.632 (top-1 success 42 %), WM-feature model 0.619 (33 %), both 0.602 (38 %), frozen WM score 0.654 (46 %) — without selection bias the rankers are indistinguishable (AUC 0.60–0.65), so the outcome prior's edge above is not robust.

## Transfer comparison (selection file selections_xfer.json, score variant J2+ar, reps [0])

Status: primary selectors complete on 22 / 22 eligible tasks; 0 of 74 declared episodes pending; ineligible (robot-free settle drift) 0. Universal fixed configuration (dev-chosen): **screwdriver|014|wall_my** (dev success 59.4 %, in-sample). Reference grasps: screwdriver 127, hammer 068, spatula 087, mug 037.

**Transfer (H5, exploratory): primary selectors on all 22 tasks (objects outside W32 training):**

| selector | end-to-end success [95 %] | vs universal fixed: Δ pp [task bootstrap] [object-clustered] | discordant (+/−) | McNemar p |
|---|---|---|---|---|
| Universal fixed configuration (dev-chosen) (`fixed`) | 17/22 = 77.3 % [56.6, 89.9] | +0.0 [+0.0, +0.0] [+0.0, +0.0] | 0 / 0 | 1.000 |
| Random feasible configuration (`random`) | 12/22 = 54.5 % [34.7, 73.1] | -22.7 [-45.5, +0.0] [-43.5, -4.3] | 1 / 6 | 0.125 |
| Geometry / screening selector (no learned dynamics) (`geo`) | 16/22 = 72.7 % [51.8, 86.8] | -4.5 [-22.7, +9.1] [-18.2, +9.1] | 1 / 2 | 1.000 |
| WM selects tool + grasp + fixture (ours) (`wm_TGF`) | 17/22 = 77.3 % [56.6, 89.9] | +0.0 [-13.6, +13.6] [-13.0, +13.0] | 1 / 1 | 1.000 |

* Transfer: WM TGF vs universal fixed +0.0 pp (McNemar p 1.000); vs geometry +4.5 pp (p 1.000); exploratory, 22 tasks on 4 objects.

## Transfer2 comparison (selection file selections_xfer2.json, score variant J2+ar, reps [0])

Status: primary selectors complete on 24 / 24 eligible tasks; 0 of 79 declared episodes pending; ineligible (robot-free settle drift) 0. Universal fixed configuration (dev-chosen): **screwdriver|014|wall_my** (dev success 59.4 %, in-sample). Reference grasps: screwdriver 127, hammer 068, spatula 087, mug 037.

**Transfer extension (H5, exploratory): primary selectors on all 24 tasks (objects outside W32 training):**

| selector | end-to-end success [95 %] | vs universal fixed: Δ pp [task bootstrap] [object-clustered] | discordant (+/−) | McNemar p |
|---|---|---|---|---|
| Universal fixed configuration (dev-chosen) (`fixed`) | 16/24 = 66.7 % [46.7, 82.0] | +0.0 [+0.0, +0.0] [+0.0, +0.0] | 0 / 0 | 1.000 |
| Random feasible configuration (`random`) | 18/24 = 75.0 % [55.1, 88.0] | +8.3 [-8.3, +25.0] [+0.0, +25.0] | 3 / 1 | 0.625 |
| Geometry / screening selector (no learned dynamics) (`geo`) | 16/24 = 66.7 % [46.7, 82.0] | +0.0 [-12.5, +12.5] [-12.5, +12.5] | 1 / 1 | 1.000 |
| WM selects tool + grasp + fixture (ours) (`wm_TGF`) | 18/24 = 75.0 % [55.1, 88.0] | +8.3 [-8.3, +25.0] [+0.0, +16.7] | 3 / 1 | 0.625 |

* Transfer: WM TGF vs universal fixed +8.3 pp (McNemar p 0.625); vs geometry +8.3 pp (p 0.625); exploratory, 24 tasks on 4 objects.

**Transfer, both sets pooled (46 tasks on 8 objects outside W32 training):** `fixed` 33/46 = 71.7 %; `random` 30/46 = 65.2 %; `geo` 32/46 = 69.6 %; `wm_TGF` 35/46 = 76.1 %; WM TGF − fixed +4.3 pp [-6.5, 15.2], McNemar p 0.688; WM TGF − geometry +6.5 pp (p 0.453).

