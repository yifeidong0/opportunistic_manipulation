# Phase 3.4 results (generated 2026-11-10 03:32 CET, commit c0b9a6f, scripts/v34/analyze34.py)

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

## Test comparison (selection file selections_main.json, score variant J2+ar, reps [0])

Status: primary selectors complete on 33 / 192 eligible tasks; all selectors complete on 31 block-A tasks; 511 of 901 declared episodes pending; ineligible (robot-free settle drift) 0. Universal fixed configuration (dev-chosen): **screwdriver|014|wall_my** (dev success 59.4 %, in-sample). Reference grasps: screwdriver 127, hammer 068, spatula 087, mug 037.

**Primary comparison (H1, H2) on all 33 tasks with the primary selectors complete (blocks A + B):**

| selector | end-to-end success [95 %] | vs universal fixed: Δ pp [task bootstrap] [object-clustered] | discordant (+/−) | McNemar p |
|---|---|---|---|---|
| Universal fixed configuration (dev-chosen) (`fixed`) | 21/33 = 63.6 % [46.6, 77.8] | +0.0 [+0.0, +0.0] [+0.0, +0.0] | 0 / 0 | 1.000 |
| Random feasible configuration (`random`) | 17/33 = 51.5 % [35.2, 67.5] | -12.1 [-27.3, +3.0] [-30.8, +0.0] | 2 / 6 | 0.289 |
| Geometry / screening selector (no learned dynamics) (`geo`) | 19/33 = 57.6 % [40.8, 72.8] | -6.1 [-21.2, +12.1] [-22.2, +7.7] | 3 / 5 | 0.727 |
| WM selects tool + grasp + fixture (ours) (`wm_TGF`) | 21/33 = 63.6 % [46.6, 77.8] | +0.0 [-15.2, +15.2] [-11.1, +15.4] | 3 / 3 | 1.000 |

* **H1** WM TGF vs universal fixed: +0.0 pp, McNemar p 1.000, Holm-adjusted 1.000.
* **H2** WM TGF vs geometry/screening: +6.1 pp [-12.1, +21.2] (object-clustered [+0.0, +11.1]), discordant 5/3, McNemar p 0.727, Holm-adjusted 1.000.

### All selectors on block A (31 tasks complete)

| selector | end-to-end success [95 %] | vs universal fixed: Δ pp [task bootstrap] [object-clustered] | discordant (+/−) | McNemar p |
|---|---|---|---|---|
| Universal fixed configuration (dev-chosen) (`fixed`) | 21/31 = 67.7 % [50.1, 81.4] | +0.0 [+0.0, +0.0] [+0.0, +0.0] | 0 / 0 | 1.000 |
| Object-specific fixed configuration (dev-chosen) (`objfix`) | 17/31 = 54.8 % [37.8, 70.8] | -12.9 [-32.3, +6.5] [-25.0, +0.0] | 4 / 8 | 0.388 |
| Task-type-specific fixed configuration (dev-chosen) (`stratfix`) | 15/31 = 48.4 % [32.0, 65.2] | -19.4 [-35.5, -3.2] [-28.6, -16.7] | 1 / 7 | 0.070 |
| Universal configuration chosen by the WM (mean predicted score over dev tasks, no outcomes) (`wm_univ`) | 22/31 = 71.0 % [53.4, 83.9] | +3.2 [-9.7, +16.1] [-14.3, +16.7] | 3 / 2 | 1.000 |
| Object-specific configuration chosen by the WM (mean predicted score over the object's dev tasks) (`wm_objfix`) | 19/31 = 61.3 % [43.8, 76.3] | -6.5 [-22.6, +9.7] [-14.3, +0.0] | 2 / 4 | 0.688 |
| Random feasible configuration (`random`) | 16/31 = 51.6 % [34.8, 68.0] | -16.1 [-32.3, +0.0] [-33.3, +0.0] | 1 / 6 | 0.125 |
| Geometry / screening selector (no learned dynamics) (`geo`) | 19/31 = 61.3 % [43.8, 76.3] | -6.5 [-25.8, +9.8] [-28.6, +8.3] | 3 / 5 | 0.727 |
| WM sequential tool → grasp → fixture (`seq`) | 19/31 = 61.3 % [43.8, 76.3] | -6.5 [-22.6, +9.7] [-16.7, +8.3] | 2 / 4 | 0.688 |
| WM selects tool (`wm_T`) | 16/31 = 51.6 % [34.8, 68.0] | -16.1 [-35.5, +3.2] [-28.6, +0.0] | 2 / 7 | 0.180 |
| WM selects grasp (`wm_G`) | 16/31 = 51.6 % [34.8, 68.0] | -16.1 [-29.0, -3.2] [-33.3, +0.0] | 0 / 5 | 0.062 |
| WM selects fixture (`wm_F`) | 23/31 = 74.2 % [56.8, 86.3] | +6.5 [-6.5, +19.4] [+0.0, +16.7] | 3 / 1 | 0.625 |
| WM selects tool + grasp (`wm_TG`) | 17/31 = 54.8 % [37.8, 70.8] | -12.9 [-29.0, +0.0] [-25.0, +0.0] | 1 / 5 | 0.219 |
| WM selects tool + fixture (`wm_TF`) | 20/31 = 64.5 % [46.9, 78.9] | -3.2 [-19.4, +12.9] [-16.7, +16.7] | 3 / 4 | 1.000 |
| WM selects grasp + fixture (`wm_GF`) | 21/31 = 67.7 % [50.1, 81.4] | +0.0 [-16.1, +16.1] [-8.3, +8.3] | 3 / 3 | 1.000 |
| WM selects tool + grasp + fixture (ours) (`wm_TGF`) | 21/31 = 67.7 % [50.1, 81.4] | +0.0 [-16.1, +16.1] [-14.3, +16.7] | 3 / 3 | 1.000 |

**Eight-arm decomposition** (WM selection inside nested candidate sets around the universal fixed configuration):

| arm | success | gain over fixed (pp) |
|---|---|---|
| fixed | 21/31 = 67.7 % | +0.0 |
| wm_T | 16/31 = 51.6 % | -16.1 |
| wm_G | 16/31 = 51.6 % | -16.1 |
| wm_F | 23/31 = 74.2 % | +6.5 |
| wm_TG | 17/31 = 54.8 % | -12.9 |
| wm_TF | 20/31 = 64.5 % | -3.2 |
| wm_GF | 21/31 = 67.7 % | +0.0 |
| wm_TGF | 21/31 = 67.7 % | +0.0 |

* Interaction I_TG = S_TG − S_T − S_G + S_fixed = +19.4 pp [+3.2, +35.5] (exploratory).
* Interaction I_TF = S_TF − S_T − S_F + S_fixed = +6.5 pp [-9.7, +22.6] (exploratory).
* Interaction I_GF = S_GF − S_G − S_F + S_fixed = +9.7 pp [+0.0, +22.6] (exploratory).

| stratum | n | fixed | objfix | stratfix | wm_univ | wm_objfix | random | geo | seq | wm_T | wm_G | wm_F | wm_TG | wm_TF | wm_GF | wm_TGF |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pos | 9 | 100 % | 89 % | 100 % | 100 % | 89 % | 89 % | 67 % | 89 % | 89 % | 89 % | 100 % | 89 % | 89 % | 100 % | 100 % |
| yaw | 9 | 67 % | 56 % | 44 % | 78 % | 78 % | 56 % | 78 % | 67 % | 44 % | 56 % | 89 % | 56 % | 67 % | 89 % | 67 % |
| face | 7 | 57 % | 14 % | 14 % | 71 % | 43 % | 29 % | 43 % | 29 % | 14 % | 29 % | 43 % | 14 % | 29 % | 29 % | 29 % |
| pose_yaw | 4 | 25 % | 50 % | 25 % | 25 % | 25 % | 0 % | 50 % | 50 % | 50 % | 0 % | 50 % | 50 % | 75 % | 25 % | 75 % |
| pose_face | 2 | 50 % | 50 % | 0 % | 0 % | 0 % | 50 % | 50 % | 50 % | 50 % | 50 % | 50 % | 50 % | 50 % | 50 % | 50 % |

| object | n | fixed | objfix | stratfix | wm_univ | wm_objfix | random | geo | seq | wm_T | wm_G | wm_F | wm_TG | wm_TF | wm_GF | wm_TGF |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 036_wood_block | 12 | 58 % | 33 % | 42 % | 75 % | 50 % | 25 % | 50 % | 42 % | 33 % | 25 % | 58 % | 33 % | 42 % | 50 % | 50 % |
| 061_foam_brick | 12 | 67 % | 58 % | 50 % | 67 % | 67 % | 67 % | 75 % | 75 % | 67 % | 58 % | 83 % | 58 % | 83 % | 75 % | 83 % |
| 073-a_lego_duplo | 7 | 86 % | 86 % | 57 % | 71 % | 71 % | 71 % | 57 % | 71 % | 57 % | 86 % | 86 % | 86 % | 71 % | 86 % | 71 % |
| macro-average over objects | 3 | 70.2 % | 59.1 % | 49.6 % | 71.0 % | 62.7 % | 54.4 % | 60.7 % | 62.7 % | 52.4 % | 56.3 % | 75.8 % | 59.1 % | 65.5 % | 70.2 % | 68.3 % |

**Ranking on test** (frozen score J2+ar, within-task over the 2–11 configurations executed per block-A task): mean AUC 0.579 over 21 tasks with mixed outcomes, pair-weighted 0.613.

| selector | success | timeout | drop | object lost | acquisition fail | transport drop | workspace | invalid start | other |
|---|---|---|---|---|---|---|---|---|---|
| fixed | 21 | 2 | 3 | 5 | 0 | 0 | 0 | 0 | 0 |
| objfix | 17 | 9 | 0 | 2 | 0 | 1 | 2 | 0 | 0 |
| stratfix | 15 | 8 | 2 | 0 | 5 | 0 | 0 | 1 | 0 |
| wm_univ | 22 | 3 | 0 | 3 | 0 | 0 | 1 | 2 | 0 |
| wm_objfix | 19 | 3 | 0 | 6 | 0 | 0 | 2 | 1 | 0 |
| random | 16 | 4 | 2 | 4 | 2 | 0 | 2 | 1 | 0 |
| geo | 19 | 2 | 3 | 6 | 0 | 0 | 0 | 1 | 0 |
| seq | 19 | 6 | 3 | 1 | 1 | 0 | 0 | 1 | 0 |
| wm_T | 16 | 10 | 3 | 1 | 1 | 0 | 0 | 0 | 0 |
| wm_G | 16 | 3 | 3 | 5 | 0 | 0 | 2 | 2 | 0 |
| wm_F | 23 | 0 | 0 | 7 | 0 | 0 | 1 | 0 | 0 |
| wm_TG | 17 | 7 | 2 | 4 | 1 | 0 | 0 | 0 | 0 |
| wm_TF | 20 | 5 | 2 | 2 | 0 | 0 | 1 | 1 | 0 |
| wm_GF | 21 | 1 | 1 | 6 | 0 | 0 | 0 | 2 | 0 |
| wm_TGF | 21 | 3 | 1 | 5 | 0 | 0 | 1 | 0 | 0 |

**What the WM TGF selector chose** (counts over complete tasks):

| object | tools chosen | grasps chosen | fixtures chosen |
|---|---|---|---|
| 036_wood_block | screwdriver 5, spatula 3, mug 2, hammer 2 | 014 3, 087 3, 127 2, 037 2, 068 2 | none 7, wall_my 3, wall_px 2 |
| 061_foam_brick | screwdriver 5, mug 3, hammer 2, spatula 2 | 014 3, 127 2, 068 2, 087 2, 037 2, 012 1 | none 9, wall_px 2, wall_my 1 |
| 073-a_lego_duplo | screwdriver 5, mug 2 | 014 4, 037 2, 127 1 | none 5, wall_my 1, wall_px 1 |

**Compute.** WM selection: 423 s per task on one CPU core (median 428 s; 19.8 configurations; 21.2 s per configuration for two imagined controller decisions, each = proposal generation + IK walk + W32 rollouts of ≈ 24 proposals × 5 members + the re-roll with release tail; 16 parallel jobs share 16 cores, so single-job times are ≈ 2–3× the uncontended ones). Execution: 124 s wall per episode (acquisition + transport + ≤ 600 actions). Fixed, random and lookup selectors cost no model evaluation; the geometry selector reuses the reach count of the scorer's IK walk.

