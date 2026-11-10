# Phase 3.4 results (generated 2026-11-10 05:06 CET, commit 9009a7a, scripts/v34/analyze34.py)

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

### Repeatability: seed-1 replicate (65 (task, configuration) pairs, no-fixture configurations, face / joint-pose / yaw dev tasks)

* Same outcome on both seeds: 84.6 % (Cohen's κ 0.68); success rate seed 0 40.0 % vs seed 1 43.1 %; P(success on seed 1 | success on seed 0) = 84.6 %, P(success on seed 1 | failure on seed 0) = 15.4 %.
* Honest oracle over these 9 tasks and the 8 no-fixture configurations: choosing a configuration that succeeded on seed 0 and running it again on seed 1 succeeds in 44.4 % (vs 77.8 % in hindsight on seed 0); the best single configuration on seed 0 (hammer|123|none) succeeds in 44.4 % on seed 1.

## Test comparison (selection file selections_main.json, score variant J2+ar, reps [0])

Status: primary selectors complete on 98 / 192 eligible tasks; all selectors complete on 88 block-A tasks; 176 of 950 declared episodes pending; ineligible (robot-free settle drift) 0. Universal fixed configuration (dev-chosen): **screwdriver|014|wall_my** (dev success 59.4 %, in-sample). Reference grasps: screwdriver 127, hammer 068, spatula 087, mug 037.

**Primary comparison (H1, H2) on all 98 tasks with the primary selectors complete (blocks A + B):**

| selector | end-to-end success [95 %] | vs universal fixed: Δ pp [task bootstrap] [object-clustered] | discordant (+/−) | McNemar p |
|---|---|---|---|---|
| Universal fixed configuration (dev-chosen) (`fixed`) | 58/98 = 59.2 % [49.3, 68.4] | +0.0 [+0.0, +0.0] [+0.0, +0.0] | 0 / 0 | 1.000 |
| Random feasible configuration (`random`) | 54/98 = 55.1 % [45.2, 64.6] | -4.1 [-12.2, +4.1] [-11.1, +3.3] | 7 / 11 | 0.481 |
| Geometry / screening selector (no learned dynamics) (`geo`) | 54/98 = 55.1 % [45.2, 64.6] | -4.1 [-11.2, +3.1] [-8.6, +1.0] | 5 / 9 | 0.424 |
| WM selects tool + grasp + fixture (ours) (`wm_TGF`) | 58/98 = 59.2 % [49.3, 68.4] | +0.0 [-8.2, +8.2] [-8.7, +9.6] | 8 / 8 | 1.000 |

* **H1** WM TGF vs universal fixed: +0.0 pp, McNemar p 1.000, Holm-adjusted 1.000.
* **H2** WM TGF vs geometry/screening: +4.1 pp [-4.1, +12.2] (object-clustered [-3.6, +11.1]), discordant 11/7, McNemar p 0.481, Holm-adjusted 0.961.

### All selectors on block A (88 tasks complete)

| selector | end-to-end success [95 %] | vs universal fixed: Δ pp [task bootstrap] [object-clustered] | discordant (+/−) | McNemar p |
|---|---|---|---|---|
| Universal fixed configuration (dev-chosen) (`fixed`) | 52/88 = 59.1 % [48.6, 68.8] | +0.0 [+0.0, +0.0] [+0.0, +0.0] | 0 / 0 | 1.000 |
| Object-specific fixed configuration (dev-chosen) (`objfix`) | 44/88 = 50.0 % [39.8, 60.2] | -9.1 [-18.2, -1.1] [-15.0, -3.8] | 4 / 12 | 0.077 |
| Task-type-specific fixed configuration (dev-chosen) (`stratfix`) | 41/88 = 46.6 % [36.5, 56.9] | -12.5 [-21.6, -3.4] [-17.7, -5.6] | 3 / 14 | 0.013 |
| Universal configuration chosen by the WM (mean predicted score over dev tasks, no outcomes) (`wm_univ`) | 57/88 = 64.8 % [54.4, 73.9] | +5.7 [-2.3, +13.6] [-1.2, +13.5] | 9 / 4 | 0.267 |
| Object-specific configuration chosen by the WM (mean predicted score over the object's dev tasks) (`wm_objfix`) | 47/88 = 53.4 % [43.1, 63.5] | -5.7 [-13.6, +2.3] [-10.4, +0.0] | 5 / 10 | 0.302 |
| Random feasible configuration (`random`) | 47/88 = 53.4 % [43.1, 63.5] | -5.7 [-14.8, +2.3] [-15.6, +3.8] | 5 / 10 | 0.302 |
| Geometry / screening selector (no learned dynamics) (`geo`) | 48/88 = 54.5 % [44.2, 64.5] | -4.5 [-12.5, +3.4] [-9.4, +1.1] | 5 / 9 | 0.424 |
| WM sequential tool → grasp → fixture (`seq`) | 48/88 = 54.5 % [44.2, 64.5] | -4.5 [-13.6, +4.5] [-14.8, +5.0] | 6 / 10 | 0.454 |
| WM selects tool (`wm_T`) | 42/88 = 47.7 % [37.6, 58.0] | -11.4 [-20.5, -2.3] [-19.3, -2.5] | 5 / 15 | 0.041 |
| WM selects grasp (`wm_G`) | 44/88 = 50.0 % [39.8, 60.2] | -9.1 [-14.8, -3.4] [-17.7, -2.1] | 0 / 8 | 0.008 |
| WM selects fixture (`wm_F`) | 53/88 = 60.2 % [49.8, 69.8] | +1.1 [-4.5, +6.8] [-4.2, +7.3] | 4 / 3 | 1.000 |
| WM selects tool + grasp (`wm_TG`) | 43/88 = 48.9 % [38.7, 59.1] | -10.2 [-18.2, -2.3] [-17.0, -3.8] | 2 / 11 | 0.022 |
| WM selects tool + fixture (`wm_TF`) | 53/88 = 60.2 % [49.8, 69.8] | +1.1 [-8.0, +9.1] [-9.1, +11.2] | 8 / 7 | 1.000 |
| WM selects grasp + fixture (`wm_GF`) | 49/88 = 55.7 % [45.3, 65.6] | -3.4 [-10.2, +3.4] [-9.4, +2.8] | 4 / 7 | 0.549 |
| WM selects tool + grasp + fixture (ours) (`wm_TGF`) | 51/88 = 58.0 % [47.5, 67.7] | -1.1 [-9.1, +6.8] [-11.4, +9.4] | 6 / 7 | 1.000 |

**Eight-arm decomposition** (WM selection inside nested candidate sets around the universal fixed configuration):

| arm | success | gain over fixed (pp) |
|---|---|---|
| fixed | 52/88 = 59.1 % | +0.0 |
| wm_T | 42/88 = 47.7 % | -11.4 |
| wm_G | 44/88 = 50.0 % | -9.1 |
| wm_F | 53/88 = 60.2 % | +1.1 |
| wm_TG | 43/88 = 48.9 % | -10.2 |
| wm_TF | 53/88 = 60.2 % | +1.1 |
| wm_GF | 49/88 = 55.7 % | -3.4 |
| wm_TGF | 51/88 = 58.0 % | -1.1 |

* Interaction I_TG = S_TG − S_T − S_G + S_fixed = +10.2 pp [+2.3, +18.2] (exploratory).
* Interaction I_TF = S_TF − S_T − S_F + S_fixed = +11.4 pp [+1.1, +21.6] (exploratory).
* Interaction I_GF = S_GF − S_G − S_F + S_fixed = +4.5 pp [+1.1, +9.1] (exploratory).

| stratum | n | fixed | objfix | stratfix | wm_univ | wm_objfix | random | geo | seq | wm_T | wm_G | wm_F | wm_TG | wm_TF | wm_GF | wm_TGF |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pos | 24 | 100 % | 92 % | 100 % | 100 % | 88 % | 92 % | 88 % | 88 % | 92 % | 96 % | 100 % | 92 % | 92 % | 100 % | 100 % |
| yaw | 22 | 82 % | 68 % | 59 % | 82 % | 68 % | 73 % | 82 % | 77 % | 59 % | 73 % | 82 % | 64 % | 82 % | 82 % | 73 % |
| face | 21 | 19 % | 5 % | 5 % | 33 % | 19 % | 19 % | 19 % | 19 % | 5 % | 10 % | 14 % | 5 % | 19 % | 10 % | 14 % |
| pose_yaw | 14 | 29 % | 29 % | 21 % | 57 % | 43 % | 29 % | 29 % | 36 % | 36 % | 14 % | 43 % | 36 % | 57 % | 29 % | 50 % |
| pose_face | 7 | 29 % | 29 % | 0 % | 0 % | 14 % | 14 % | 14 % | 14 % | 14 % | 14 % | 29 % | 14 % | 14 % | 14 % | 14 % |

| object | n | fixed | objfix | stratfix | wm_univ | wm_objfix | random | geo | seq | wm_T | wm_G | wm_F | wm_TG | wm_TF | wm_GF | wm_TGF |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 036_wood_block | 12 | 58 % | 33 % | 42 % | 75 % | 50 % | 25 % | 50 % | 42 % | 33 % | 25 % | 58 % | 33 % | 42 % | 50 % | 50 % |
| 061_foam_brick | 12 | 67 % | 58 % | 50 % | 67 % | 67 % | 67 % | 75 % | 75 % | 67 % | 58 % | 83 % | 58 % | 83 % | 75 % | 83 % |
| 073-a_lego_duplo | 12 | 50 % | 50 % | 33 % | 58 % | 58 % | 58 % | 42 % | 50 % | 42 % | 50 % | 50 % | 50 % | 50 % | 50 % | 42 % |
| BlackBlack_Nintendo_3DSXL | 12 | 58 % | 50 % | 50 % | 58 % | 50 % | 58 % | 50 % | 58 % | 50 % | 42 % | 58 % | 50 % | 58 % | 50 % | 58 % |
| COAST_GUARD_BOAT | 12 | 58 % | 42 % | 50 % | 58 % | 42 % | 58 % | 58 % | 25 % | 33 % | 58 % | 50 % | 33 % | 42 % | 50 % | 42 % |
| Ecoforms_Plant_Container_QP_ | 12 | 50 % | 42 % | 42 % | 75 % | 42 % | 42 % | 50 % | 58 % | 50 % | 50 % | 58 % | 50 % | 75 % | 58 % | 75 % |
| Great_Dinos_Triceratops_Toy | 4 | 75 % | 75 % | 100 % | 75 % | 75 % | 100 % | 75 % | 100 % | 100 % | 75 % | 75 % | 75 % | 75 % | 75 % | 75 % |
| Schleich_African_Black_Rhino | 12 | 67 % | 67 % | 42 % | 58 % | 58 % | 50 % | 50 % | 58 % | 42 % | 58 % | 58 % | 58 % | 67 % | 50 % | 50 % |
| macro-average over objects | 8 | 60.4 % | 52.1 % | 51.0 % | 65.6 % | 55.2 % | 57.3 % | 56.2 % | 58.3 % | 52.1 % | 52.1 % | 61.5 % | 51.0 % | 61.5 % | 57.3 % | 59.4 % |

**Ranking on test** (frozen score J2+ar, within-task over the 2–12 configurations executed per block-A task): mean AUC 0.579 over 44 tasks with mixed outcomes, pair-weighted 0.588.

| selector | success | timeout | drop | object lost | acquisition fail | transport drop | workspace | invalid start | other |
|---|---|---|---|---|---|---|---|---|---|
| fixed | 52 | 17 | 7 | 9 | 0 | 0 | 2 | 1 | 0 |
| objfix | 44 | 25 | 9 | 4 | 0 | 1 | 3 | 2 | 0 |
| stratfix | 41 | 21 | 8 | 0 | 12 | 0 | 0 | 6 | 0 |
| wm_univ | 57 | 15 | 1 | 8 | 0 | 0 | 3 | 4 | 0 |
| wm_objfix | 47 | 11 | 13 | 10 | 0 | 0 | 5 | 2 | 0 |
| random | 47 | 16 | 6 | 7 | 5 | 0 | 3 | 4 | 0 |
| geo | 48 | 20 | 6 | 8 | 0 | 0 | 2 | 4 | 0 |
| seq | 48 | 25 | 7 | 4 | 1 | 0 | 0 | 3 | 0 |
| wm_T | 42 | 30 | 7 | 3 | 1 | 0 | 1 | 4 | 0 |
| wm_G | 44 | 20 | 5 | 11 | 0 | 0 | 5 | 3 | 0 |
| wm_F | 53 | 13 | 4 | 11 | 0 | 0 | 3 | 4 | 0 |
| wm_TG | 43 | 22 | 9 | 8 | 2 | 0 | 2 | 2 | 0 |
| wm_TF | 53 | 20 | 5 | 5 | 0 | 0 | 1 | 4 | 0 |
| wm_GF | 49 | 14 | 5 | 13 | 0 | 0 | 2 | 5 | 0 |
| wm_TGF | 51 | 17 | 5 | 9 | 0 | 0 | 2 | 4 | 0 |

**What the WM TGF selector chose** (counts over complete tasks):

| object | tools chosen | grasps chosen | fixtures chosen |
|---|---|---|---|
| 036_wood_block | screwdriver 5, spatula 3, mug 2, hammer 2 | 014 3, 087 3, 127 2, 037 2, 068 2 | none 7, wall_my 3, wall_px 2 |
| 061_foam_brick | screwdriver 5, mug 3, hammer 2, spatula 2 | 014 3, 127 2, 068 2, 087 2, 037 2, 012 1 | none 9, wall_px 2, wall_my 1 |
| 073-a_lego_duplo | screwdriver 9, mug 2, spatula 1 | 014 8, 037 2, 127 1, 087 1 | none 10, wall_my 1, wall_px 1 |
| BlackBlack_Nintendo_3DSXL | screwdriver 4, mug 4, spatula 2, hammer 2 | 037 4, 127 2, 014 2, 087 2, 123 1, 068 1 | none 10, wall_my 1, wall_px 1 |
| COAST_GUARD_BOAT | screwdriver 6, spatula 3, mug 2, hammer 1 | 014 4, 012 2, 127 2, 009 2, 068 1, 087 1 | none 9, wall_px 2, wall_my 1 |
| Ecoforms_Plant_Container_QP_ | screwdriver 6, mug 5, hammer 1 | 037 5, 014 3, 127 3, 068 1 | none 9, wall_my 2, wall_px 1 |
| Great_Dinos_Triceratops_Toy | screwdriver 3, mug 1 | 014 2, 127 1, 037 1 | none 3, wall_my 1 |
| Schleich_African_Black_Rhino | screwdriver 8, mug 4 | 014 6, 037 4, 127 2 | none 6, wall_px 4, wall_my 2 |

**Compute.** WM selection: 421 s per task on one CPU core (median 423 s; 19.9 configurations; 20.9 s per configuration for two imagined controller decisions, each = proposal generation + IK walk + W32 rollouts of ≈ 24 proposals × 5 members + the re-roll with release tail; 16 parallel jobs share 16 cores, so single-job times are ≈ 2–3× the uncontended ones). Execution: 121 s wall per episode (acquisition + transport + ≤ 600 actions). Fixed, random and lookup selectors cost no model evaluation; the geometry selector reuses the reach count of the scorer's IK walk.

## Transfer comparison (selection file selections_xfer.json, score variant J2+ar, reps [0])

Status: primary selectors complete on 22 / 22 eligible tasks; 0 of 74 declared episodes pending; ineligible (robot-free settle drift) 0. Universal fixed configuration (dev-chosen): **screwdriver|014|wall_my** (dev success 59.4 %, in-sample). Reference grasps: screwdriver 127, hammer 068, spatula 087, mug 037.

**Transfer (H5, exploratory): primary selectors on all 22 transfer tasks (objects outside W32 training):**

| selector | end-to-end success [95 %] | vs universal fixed: Δ pp [task bootstrap] [object-clustered] | discordant (+/−) | McNemar p |
|---|---|---|---|---|
| Universal fixed configuration (dev-chosen) (`fixed`) | 17/22 = 77.3 % [56.6, 89.9] | +0.0 [+0.0, +0.0] [+0.0, +0.0] | 0 / 0 | 1.000 |
| Random feasible configuration (`random`) | 12/22 = 54.5 % [34.7, 73.1] | -22.7 [-45.5, +0.0] [-43.5, -4.3] | 1 / 6 | 0.125 |
| Geometry / screening selector (no learned dynamics) (`geo`) | 16/22 = 72.7 % [51.8, 86.8] | -4.5 [-22.7, +9.1] [-18.2, +9.1] | 1 / 2 | 1.000 |
| WM selects tool + grasp + fixture (ours) (`wm_TGF`) | 17/22 = 77.3 % [56.6, 89.9] | +0.0 [-13.6, +13.6] [-13.0, +13.0] | 1 / 1 | 1.000 |

* Transfer: WM TGF vs universal fixed +0.0 pp (McNemar p 1.000); vs geometry +4.5 pp (p 1.000); exploratory, 22 tasks on 4 objects.

