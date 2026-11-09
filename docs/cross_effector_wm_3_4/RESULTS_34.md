# Phase 3.4 results (generated 2026-11-09 23:53 CET, commit 81f9d6b, scripts/v34/analyze34.py)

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

Records 157 / 640 admissible (task, configuration) episodes; complete task rows 7 / 32 (eligible dev tasks; 0 ineligible by the robot-free settle check).

### Success per configuration (complete dev rows; an inadmissible wall falls back to no fixture)

| configuration | success | rate [95 %] | admissible as listed |
|---|---|---|---|
| hammer|123|none | 6/7 = 85.7 % | [48.7, 97.4] | 7/7 |
| hammer|123|wall_px | 5/7 = 71.4 % | [35.9, 91.8] | 4/7 |
| hammer|068|wall_my | 5/7 = 71.4 % | [35.9, 91.8] | 6/7 |
| spatula|087|none | 5/7 = 71.4 % | [35.9, 91.8] | 7/7 |
| spatula|087|wall_my | 5/7 = 71.4 % | [35.9, 91.8] | 6/7 |
| screwdriver|127|none | 4/7 = 57.1 % | [25.0, 84.2] | 7/7 |
| screwdriver|127|wall_px | 4/7 = 57.1 % | [25.0, 84.2] | 4/7 |
| screwdriver|127|wall_my | 4/7 = 57.1 % | [25.0, 84.2] | 6/7 |
| screwdriver|014|none | 4/7 = 57.1 % | [25.0, 84.2] | 7/7 |
| screwdriver|014|wall_px | 4/7 = 57.1 % | [25.0, 84.2] | 4/7 |
| screwdriver|014|wall_my | 4/7 = 57.1 % | [25.0, 84.2] | 6/7 |
| hammer|123|wall_my | 4/7 = 57.1 % | [25.0, 84.2] | 6/7 |
| hammer|068|none | 4/7 = 57.1 % | [25.0, 84.2] | 7/7 |
| hammer|068|wall_px | 4/7 = 57.1 % | [25.0, 84.2] | 4/7 |
| spatula|087|wall_px | 4/7 = 57.1 % | [25.0, 84.2] | 4/7 |
| spatula|009|none | 4/7 = 57.1 % | [25.0, 84.2] | 7/7 |
| spatula|009|wall_px | 4/7 = 57.1 % | [25.0, 84.2] | 4/7 |
| mug|037|none | 4/7 = 57.1 % | [25.0, 84.2] | 7/7 |
| mug|012|none | 4/7 = 57.1 % | [25.0, 84.2] | 7/7 |
| mug|012|wall_px | 4/7 = 57.1 % | [25.0, 84.2] | 4/7 |
| spatula|009|wall_my | 3/7 = 42.9 % | [15.8, 75.0] | 6/7 |
| mug|037|wall_px | 3/7 = 42.9 % | [15.8, 75.0] | 4/7 |
| mug|037|wall_my | 3/7 = 42.9 % | [15.8, 75.0] | 6/7 |
| mug|012|wall_my | 2/7 = 28.6 % | [8.2, 64.1] | 6/7 |

### Marginals (mean over the other two choices, complete rows)

| choice | success rate |
|---|---|
| tool screwdriver | 57.1 % |
| tool hammer | 66.7 % |
| tool spatula | 59.5 % |
| tool mug | 47.6 % |
| grasp slot a (127, 123, 087, 037) | 60.7 % |
| grasp slot b (014, 068, 009, 012) | 54.8 % |
| fixture none (tasks where admissible: 7) | 62.5 % |
| fixture wall_px (tasks where admissible: 4) | 46.9 % |
| fixture wall_my (tasks where admissible: 6) | 45.8 % |

### Best tool and grasp per object and per task type in hindsight (dev; successes over tasks × 3 fixture options)

| group | n tasks | screwdriver :127 | screwdriver :014 | hammer :123 | hammer :068 | spatula :087 | spatula :009 | mug :037 | mug :012 | best |
|---|---|---|---|---|---|---|---|---|---|---|
| object: 036_wood_block | 4 | 50 % | 50 % | 67 % | 58 % | 58 % | 42 % | 42 % | 50 % | hammer :123 |
| object: 061_foam_brick | 3 | 67 % | 67 % | 78 % | 67 % | 78 % | 67 % | 56 % | 44 % | hammer :123, spatula :087 |
| stratum: pos | 2 | 100 % | 100 % | 100 % | 100 % | 100 % | 100 % | 83 % | 83 % | screwdriver :127, screwdriver :014, hammer :123, hammer :068, spatula :087, spatula :009 |
| stratum: yaw | 2 | 100 % | 100 % | 100 % | 100 % | 100 % | 83 % | 83 % | 83 % | screwdriver :127, screwdriver :014, hammer :123, hammer :068, spatula :087 |
| stratum: face | 2 | 0 % | 0 % | 17 % | 0 % | 17 % | 0 % | 0 % | 0 % | hammer :123, spatula :087 |
| stratum: pose_yaw | 1 | 0 % | 0 % | 67 % | 33 % | 33 % | 0 % | 0 % | 0 % | hammer :123 |

### Selection opportunity, execution ceiling, ranking quality

* Hindsight oracle (any configuration succeeds; optimistic, chosen and scored on the same single-seed runs): 6/7 = 85.7 %.
* Best single configuration in hindsight (hammer|123|none, in-sample): 6/7 = 85.7 %; mean configuration (= random expectation): 57.7 %.
* Execution ceiling: 1 / 7 tasks where no configuration succeeds; 1 tasks where every configuration succeeds; informative tasks (mixed outcomes): 5.

| stratum | tasks | oracle | best fixed (in-sample) | mean configuration |
|---|---|---|---|---|
| face | 2 | 50 % | 50 % | 4 % |
| pos | 2 | 100 % | 100 % | 96 % |
| pose_yaw | 1 | 100 % | 100 % | 17 % |
| yaw | 2 | 100 % | 100 % | 94 % |

**Ranking quality of the outer score variants on dev** (within-task AUC over admissible configurations; top-1 = success of the configuration each variant ranks first, by lookup in the crossed matrix).

| variant | tasks scored | within-task AUC (mean over informative tasks) | pair-weighted AUC | top-1 success | top-1 on informative tasks |
|---|---|---|---|---|---|
| J0 (reps 0) | 7 | 0.523 (5 tasks) | 0.489 | 4/7 = 57.1 % | 3/5 = 60.0 % |
| J1 (reps 0) | 7 | 0.525 (5 tasks) | 0.489 | 4/7 = 57.1 % | 3/5 = 60.0 % |
| Jmin (reps 0) | 7 | 0.457 (5 tasks) | 0.393 | 4/7 = 57.1 % | 3/5 = 60.0 % |
| J2 (reps 0) | 7 | 0.492 (5 tasks) | 0.438 | 4/7 = 57.1 % | 3/5 = 60.0 % |
| J2m (reps 0) | 7 | 0.457 (5 tasks) | 0.399 | 4/7 = 57.1 % | 3/5 = 60.0 % |
| J0+a (reps 0) | 7 | 0.540 (5 tasks) | 0.511 | 4/7 = 57.1 % | 3/5 = 60.0 % |
| J1+a (reps 0) | 7 | 0.545 (5 tasks) | 0.511 | 4/7 = 57.1 % | 3/5 = 60.0 % |
| Jmin+a (reps 0) | 7 | 0.510 (5 tasks) | 0.461 | 4/7 = 57.1 % | 3/5 = 60.0 % |
| J2+a (reps 0) | 7 | 0.540 (5 tasks) | 0.494 | 5/7 = 71.4 % | 4/5 = 80.0 % |
| J2m+a (reps 0) | 7 | 0.516 (5 tasks) | 0.472 | 4/7 = 57.1 % | 3/5 = 60.0 % |

Reach fraction alone (geometry ingredient) as a ranker: within-task AUC 0.327 (5 tasks), pair-weighted 0.374.

Outcome taxonomy over all complete-row dev episodes: success 72, timeout 22, cube_lost 20, drop 14, acquisition_failed 4, tcp_out_of_workspace 3, invalid_start 1.

## Test comparison

Not started (selections not frozen yet).

