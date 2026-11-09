# Phase 3.4 results (generated 2026-11-10 00:48 CET, commit 69b5356, scripts/v34/analyze34.py)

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

Records 336 / 640 admissible (task, configuration) episodes; complete task rows 15 / 32 (eligible dev tasks; 0 ineligible by the robot-free settle check).

### Success per configuration (complete dev rows; an inadmissible wall falls back to no fixture)

| configuration | success | rate [95 %] | admissible as listed |
|---|---|---|---|
| hammer|123|none | 9/15 = 60.0 % | [35.7, 80.2] | 15/15 |
| screwdriver|127|wall_px | 8/15 = 53.3 % | [30.1, 75.2] | 11/15 |
| screwdriver|127|wall_my | 8/15 = 53.3 % | [30.1, 75.2] | 12/15 |
| screwdriver|014|wall_my | 8/15 = 53.3 % | [30.1, 75.2] | 12/15 |
| hammer|068|wall_my | 8/15 = 53.3 % | [30.1, 75.2] | 12/15 |
| spatula|087|wall_px | 8/15 = 53.3 % | [30.1, 75.2] | 11/15 |
| spatula|087|wall_my | 8/15 = 53.3 % | [30.1, 75.2] | 12/15 |
| spatula|009|none | 8/15 = 53.3 % | [30.1, 75.2] | 15/15 |
| screwdriver|127|none | 7/15 = 46.7 % | [24.8, 69.9] | 15/15 |
| screwdriver|014|none | 7/15 = 46.7 % | [24.8, 69.9] | 15/15 |
| screwdriver|014|wall_px | 7/15 = 46.7 % | [24.8, 69.9] | 11/15 |
| hammer|123|wall_px | 7/15 = 46.7 % | [24.8, 69.9] | 11/15 |
| hammer|068|none | 7/15 = 46.7 % | [24.8, 69.9] | 15/15 |
| spatula|087|none | 7/15 = 46.7 % | [24.8, 69.9] | 15/15 |
| spatula|009|wall_px | 7/15 = 46.7 % | [24.8, 69.9] | 11/15 |
| mug|037|none | 7/15 = 46.7 % | [24.8, 69.9] | 15/15 |
| mug|037|wall_px | 7/15 = 46.7 % | [24.8, 69.9] | 11/15 |
| mug|037|wall_my | 7/15 = 46.7 % | [24.8, 69.9] | 12/15 |
| mug|012|none | 7/15 = 46.7 % | [24.8, 69.9] | 15/15 |
| hammer|123|wall_my | 6/15 = 40.0 % | [19.8, 64.3] | 12/15 |
| spatula|009|wall_my | 6/15 = 40.0 % | [19.8, 64.3] | 12/15 |
| hammer|068|wall_px | 5/15 = 33.3 % | [15.2, 58.3] | 11/15 |
| mug|012|wall_px | 4/15 = 26.7 % | [10.9, 52.0] | 11/15 |
| mug|012|wall_my | 3/15 = 20.0 % | [7.0, 45.2] | 12/15 |

### Marginals (mean over the other two choices, complete rows)

| choice | success rate |
|---|---|
| tool screwdriver | 50.0 % |
| tool hammer | 46.7 % |
| tool spatula | 48.9 % |
| tool mug | 38.9 % |
| grasp slot a (127, 123, 087, 037) | 49.4 % |
| grasp slot b (014, 068, 009, 012) | 42.8 % |
| fixture none (tasks where admissible: 15) | 49.2 % |
| fixture wall_px (tasks where admissible: 11) | 40.9 % |
| fixture wall_my (tasks where admissible: 12) | 40.6 % |

### Fixture effect on dev (paired: same task, same tool and grasp)

| comparison | pairs | success with wall | success without | Δ pp [95 %] | McNemar p | drops with / without | fixture-object contact in wall episodes |
|---|---|---|---|---|---|---|---|
| wall_px vs none | 88 | 40.9 % | 47.7 % | -6.8 [-17.0, +3.4] | 0.263 | 14 / 2 | 53/88 episodes |
| wall_my vs none | 96 | 40.6 % | 45.8 % | -5.2 [-14.6, +4.2] | 0.383 | 17 / 3 | 56/96 episodes |

### Best tool and grasp per object and per task type in hindsight (dev; successes over tasks × 3 fixture options)

| group | n tasks | screwdriver :127 | screwdriver :014 | hammer :123 | hammer :068 | spatula :087 | spatula :009 | mug :037 | mug :012 | best |
|---|---|---|---|---|---|---|---|---|---|---|
| object: 036_wood_block | 4 | 50 % | 50 % | 67 % | 58 % | 58 % | 42 % | 42 % | 50 % | hammer :123 |
| object: 061_foam_brick | 4 | 50 % | 58 % | 67 % | 50 % | 75 % | 58 % | 58 % | 42 % | spatula :087 |
| object: 073-a_lego_duplo | 4 | 67 % | 50 % | 42 % | 42 % | 33 % | 58 % | 42 % | 8 % | screwdriver :127 |
| object: BlackBlack_Nintendo_3DSXL | 3 | 33 % | 33 % | 11 % | 22 % | 33 % | 22 % | 44 % | 22 % | mug :037 |
| stratum: pos | 4 | 100 % | 100 % | 83 % | 92 % | 100 % | 92 % | 92 % | 67 % | screwdriver :127, screwdriver :014, spatula :087 |
| stratum: yaw | 4 | 75 % | 67 % | 58 % | 50 % | 50 % | 50 % | 58 % | 42 % | screwdriver :127 |
| stratum: face | 3 | 11 % | 11 % | 22 % | 22 % | 22 % | 33 % | 11 % | 0 % | spatula :009 |
| stratum: pose_yaw | 4 | 8 % | 8 % | 25 % | 8 % | 25 % | 8 % | 17 % | 8 % | hammer :123, spatula :087 |

### Selection opportunity, execution ceiling, ranking quality

* Hindsight oracle (any configuration succeeds; optimistic, chosen and scored on the same single-seed runs): 13/15 = 86.7 %.
* Best single configuration in hindsight (hammer|123|none, in-sample): 9/15 = 60.0 %; mean configuration (= random expectation): 46.1 %.
* Execution ceiling: 2 / 15 tasks where no configuration succeeds; 1 tasks where every configuration succeeds; informative tasks (mixed outcomes): 12.

| stratum | tasks | oracle | best fixed (in-sample) | mean configuration |
|---|---|---|---|---|
| face | 3 | 67 % | 67 % | 17 % |
| pos | 4 | 100 % | 75 % | 91 % |
| pose_yaw | 4 | 75 % | 50 % | 14 % |
| yaw | 4 | 100 % | 50 % | 56 % |

**Ranking quality of the outer score variants on dev** (within-task AUC over admissible configurations; top-1 = success of the configuration each variant ranks first, by lookup in the crossed matrix).

| variant | tasks scored | within-task AUC (mean over informative tasks) | pair-weighted AUC | top-1 success | top-1 on informative tasks |
|---|---|---|---|---|---|
| J0 (reps 0) | 15 | 0.565 (12 tasks) | 0.504 | 7/15 = 46.7 % | 6/12 = 50.0 % |
| J1 (reps 0) | 15 | 0.568 (12 tasks) | 0.504 | 7/15 = 46.7 % | 6/12 = 50.0 % |
| Jmin (reps 0) | 15 | 0.511 (12 tasks) | 0.490 | 6/15 = 40.0 % | 5/12 = 41.7 % |
| J2 (reps 0) | 15 | 0.574 (12 tasks) | 0.518 | 7/15 = 46.7 % | 6/12 = 50.0 % |
| J2m (reps 0) | 15 | 0.549 (12 tasks) | 0.498 | 7/15 = 46.7 % | 6/12 = 50.0 % |
| J0+a (reps 0) | 15 | 0.581 (12 tasks) | 0.515 | 7/15 = 46.7 % | 6/12 = 50.0 % |
| J1+a (reps 0) | 15 | 0.587 (12 tasks) | 0.521 | 7/15 = 46.7 % | 6/12 = 50.0 % |
| Jmin+a (reps 0) | 15 | 0.544 (12 tasks) | 0.513 | 6/15 = 40.0 % | 5/12 = 41.7 % |
| J2+a (reps 0) | 15 | 0.603 (12 tasks) | 0.542 | 8/15 = 53.3 % | 7/12 = 58.3 % |
| J2m+a (reps 0) | 15 | 0.581 (12 tasks) | 0.523 | 7/15 = 46.7 % | 6/12 = 50.0 % |
| J1+ar (reps 0) | 15 | 0.596 (12 tasks) | 0.527 | 7/15 = 46.7 % | 6/12 = 50.0 % |
| J2+ar (reps 0) | 15 | 0.607 (12 tasks) | 0.545 | 7/15 = 46.7 % | 6/12 = 50.0 % |
| R+a (reps 0) | 15 | 0.604 (12 tasks) | 0.560 | 6/15 = 40.0 % | 5/12 = 41.7 % |

**Ranking quality vs imagined horizon** (score files of the 4-decision imagined closed loop; same complete dev rows):

| score | tasks | within-task AUC | pair-weighted AUC | top-1 success |
|---|---|---|---|---|
| H1 | 5 | 0.432 (5 informative) | 0.410 | 0/5 = 0.0 % |
| H2 | 5 | 0.347 (5 informative) | 0.356 | 1/5 = 20.0 % |
| H3 | 5 | 0.380 (5 informative) | 0.342 | 1/5 = 20.0 % |
| H4 | 5 | 0.390 (5 informative) | 0.349 | 1/5 = 20.0 % |
| J4 | 5 | 0.444 (5 informative) | 0.388 | 1/5 = 20.0 % |
| J4best | 5 | 0.368 (5 informative) | 0.329 | 1/5 = 20.0 % |
| J4+a | 5 | 0.499 (5 informative) | 0.435 | 1/5 = 20.0 % |
| H1+a | 5 | 0.512 (5 informative) | 0.486 | 1/5 = 20.0 % |

**First-step diagnostic** (278 dev episodes with both an imagined and an executed first decision): the imagined first decision uses the same proposal type as the executed one in 271/278; within a task, W32's predicted progress of the first primitive vs the realized progress of the executed first intention: mean Spearman ρ = 0.30 over 14 tasks (predicted 0.80 vs realized 0.35 tolerance units on average); realized first-step progress vs end-to-end success: mean ρ = 0.03 over 12 informative tasks.

Reach fraction alone (geometry ingredient) as a ranker: within-task AUC 0.352 (12 tasks), pair-weighted 0.411.

Outcome taxonomy over all complete-row dev episodes: success 134, timeout 82, drop 35, cube_lost 24, invalid_start 19, acquisition_failed 5, tcp_out_of_workspace 5.

## Test comparison

Not started (selections not frozen yet).

