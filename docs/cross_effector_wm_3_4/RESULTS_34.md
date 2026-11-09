# Phase 3.4 results (generated 2026-11-10 00:10 CET, commit 4af3f86, scripts/v34/analyze34.py)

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

Records 197 / 640 admissible (task, configuration) episodes; complete task rows 8 / 32 (eligible dev tasks; 0 ineligible by the robot-free settle check).

### Success per configuration (complete dev rows; an inadmissible wall falls back to no fixture)

| configuration | success | rate [95 %] | admissible as listed |
|---|---|---|---|
| hammer|123|none | 7/8 = 87.5 % | [52.9, 97.8] | 8/8 |
| spatula|087|wall_my | 6/8 = 75.0 % | [40.9, 92.9] | 7/8 |
| screwdriver|014|wall_my | 5/8 = 62.5 % | [30.6, 86.3] | 7/8 |
| hammer|123|wall_px | 5/8 = 62.5 % | [30.6, 86.3] | 5/8 |
| hammer|068|wall_my | 5/8 = 62.5 % | [30.6, 86.3] | 7/8 |
| spatula|087|none | 5/8 = 62.5 % | [30.6, 86.3] | 8/8 |
| spatula|087|wall_px | 5/8 = 62.5 % | [30.6, 86.3] | 5/8 |
| spatula|009|wall_px | 5/8 = 62.5 % | [30.6, 86.3] | 5/8 |
| mug|037|none | 5/8 = 62.5 % | [30.6, 86.3] | 8/8 |
| mug|012|none | 5/8 = 62.5 % | [30.6, 86.3] | 8/8 |
| screwdriver|127|none | 4/8 = 50.0 % | [21.5, 78.5] | 8/8 |
| screwdriver|127|wall_px | 4/8 = 50.0 % | [21.5, 78.5] | 5/8 |
| screwdriver|127|wall_my | 4/8 = 50.0 % | [21.5, 78.5] | 7/8 |
| screwdriver|014|none | 4/8 = 50.0 % | [21.5, 78.5] | 8/8 |
| screwdriver|014|wall_px | 4/8 = 50.0 % | [21.5, 78.5] | 5/8 |
| hammer|123|wall_my | 4/8 = 50.0 % | [21.5, 78.5] | 7/8 |
| hammer|068|none | 4/8 = 50.0 % | [21.5, 78.5] | 8/8 |
| hammer|068|wall_px | 4/8 = 50.0 % | [21.5, 78.5] | 5/8 |
| spatula|009|none | 4/8 = 50.0 % | [21.5, 78.5] | 8/8 |
| mug|037|wall_my | 4/8 = 50.0 % | [21.5, 78.5] | 7/8 |
| mug|012|wall_px | 4/8 = 50.0 % | [21.5, 78.5] | 5/8 |
| spatula|009|wall_my | 3/8 = 37.5 % | [13.7, 69.4] | 7/8 |
| mug|037|wall_px | 3/8 = 37.5 % | [13.7, 69.4] | 5/8 |
| mug|012|wall_my | 2/8 = 25.0 % | [7.1, 59.1] | 7/8 |

### Marginals (mean over the other two choices, complete rows)

| choice | success rate |
|---|---|
| tool screwdriver | 52.1 % |
| tool hammer | 60.4 % |
| tool spatula | 58.3 % |
| tool mug | 47.9 % |
| grasp slot a (127, 123, 087, 037) | 58.3 % |
| grasp slot b (014, 068, 009, 012) | 51.0 % |
| fixture none (tasks where admissible: 8) | 59.4 % |
| fixture wall_px (tasks where admissible: 5) | 42.5 % |
| fixture wall_my (tasks where admissible: 7) | 44.6 % |

### Best tool and grasp per object and per task type in hindsight (dev; successes over tasks × 3 fixture options)

| group | n tasks | screwdriver :127 | screwdriver :014 | hammer :123 | hammer :068 | spatula :087 | spatula :009 | mug :037 | mug :012 | best |
|---|---|---|---|---|---|---|---|---|---|---|
| object: 036_wood_block | 4 | 50 % | 50 % | 67 % | 58 % | 58 % | 42 % | 42 % | 50 % | hammer :123 |
| object: 061_foam_brick | 4 | 50 % | 58 % | 67 % | 50 % | 75 % | 58 % | 58 % | 42 % | spatula :087 |
| stratum: pos | 2 | 100 % | 100 % | 100 % | 100 % | 100 % | 100 % | 83 % | 83 % | screwdriver :127, screwdriver :014, hammer :123, hammer :068, spatula :087, spatula :009 |
| stratum: yaw | 2 | 100 % | 100 % | 100 % | 100 % | 100 % | 83 % | 83 % | 83 % | screwdriver :127, screwdriver :014, hammer :123, hammer :068, spatula :087 |
| stratum: face | 2 | 0 % | 0 % | 17 % | 0 % | 17 % | 0 % | 0 % | 0 % | hammer :123, spatula :087 |
| stratum: pose_yaw | 2 | 0 % | 17 % | 50 % | 17 % | 50 % | 17 % | 33 % | 17 % | hammer :123, spatula :087 |

### Selection opportunity, execution ceiling, ranking quality

* Hindsight oracle (any configuration succeeds; optimistic, chosen and scored on the same single-seed runs): 7/8 = 87.5 %.
* Best single configuration in hindsight (hammer|123|none, in-sample): 7/8 = 87.5 %; mean configuration (= random expectation): 54.7 %.
* Execution ceiling: 1 / 8 tasks where no configuration succeeds; 1 tasks where every configuration succeeds; informative tasks (mixed outcomes): 6.

| stratum | tasks | oracle | best fixed (in-sample) | mean configuration |
|---|---|---|---|---|
| face | 2 | 50 % | 50 % | 4 % |
| pos | 2 | 100 % | 100 % | 96 % |
| pose_yaw | 2 | 100 % | 100 % | 25 % |
| yaw | 2 | 100 % | 100 % | 94 % |

**Ranking quality of the outer score variants on dev** (within-task AUC over admissible configurations; top-1 = success of the configuration each variant ranks first, by lookup in the crossed matrix).

| variant | tasks scored | within-task AUC (mean over informative tasks) | pair-weighted AUC | top-1 success | top-1 on informative tasks |
|---|---|---|---|---|---|
| J0 (reps 0) | 8 | 0.505 (6 tasks) | 0.458 | 4/8 = 50.0 % | 3/6 = 50.0 % |
| J1 (reps 0) | 8 | 0.508 (6 tasks) | 0.461 | 4/8 = 50.0 % | 3/6 = 50.0 % |
| Jmin (reps 0) | 8 | 0.453 (6 tasks) | 0.408 | 4/8 = 50.0 % | 3/6 = 50.0 % |
| J2 (reps 0) | 8 | 0.477 (6 tasks) | 0.425 | 5/8 = 62.5 % | 4/6 = 66.7 % |
| J2m (reps 0) | 8 | 0.447 (6 tasks) | 0.399 | 5/8 = 62.5 % | 4/6 = 66.7 % |
| J0+a (reps 0) | 8 | 0.529 (6 tasks) | 0.497 | 4/8 = 50.0 % | 3/6 = 50.0 % |
| J1+a (reps 0) | 8 | 0.531 (6 tasks) | 0.490 | 4/8 = 50.0 % | 3/6 = 50.0 % |
| Jmin+a (reps 0) | 8 | 0.505 (6 tasks) | 0.467 | 4/8 = 50.0 % | 3/6 = 50.0 % |
| J2+a (reps 0) | 8 | 0.521 (6 tasks) | 0.467 | 6/8 = 75.0 % | 5/6 = 83.3 % |
| J2m+a (reps 0) | 8 | 0.503 (6 tasks) | 0.458 | 5/8 = 62.5 % | 4/6 = 66.7 % |
| J1+ar (reps 0) | 8 | 0.534 (6 tasks) | 0.493 | 4/8 = 50.0 % | 3/6 = 50.0 % |
| J2+ar (reps 0) | 8 | 0.512 (6 tasks) | 0.464 | 5/8 = 62.5 % | 4/6 = 66.7 % |
| R+a (reps 0) | 8 | 0.587 (6 tasks) | 0.556 | 4/8 = 50.0 % | 3/6 = 50.0 % |

**First-step diagnostic** (139 dev episodes with both an imagined and an executed first decision): the imagined first decision uses the same proposal type as the executed one in 134/139; within a task, W32's predicted progress of the first primitive vs the realized progress of the executed first intention: mean Spearman ρ = 0.38 over 7 tasks (predicted 0.86 vs realized 0.51 tolerance units on average); realized first-step progress vs end-to-end success: mean ρ = -0.10 over 6 informative tasks.

Reach fraction alone (geometry ingredient) as a ranker: within-task AUC 0.362 (6 tasks), pair-weighted 0.443.

Outcome taxonomy over all complete-row dev episodes: success 80, timeout 32, cube_lost 21, drop 18, acquisition_failed 4, tcp_out_of_workspace 3, invalid_start 2.

## Test comparison

Not started (selections not frozen yet).

