# Phase 3.6 — Report: low-fixture, tool-mounted non-prehensile manipulation with a geometry-conditioned dynamics model

Updated: 2026-11-11 19:30 CET. **Status: in progress (controller frozen 16:36; CORE36 OURS running; selectors not yet frozen).** Every number below is either marked FINAL with its denominator or PARTIAL with the pending count; RESULTS_36.md is the generated table source, FAILURES_36.md the failure taxonomy, RUN_LOG_36.md the ledger.

## 0. Research question and setting (two-minute version)
An xArm7 holds a rigidly mounted tool (47 instances, 170 grasps) and must push, pivot or re-pose a free object (36 targets) on a table with **no fixture or one fixture no taller than 10 mm** (fixture heights 2, 5, 8, 10 mm; 0 = absent). Goals are reposition (planar), reorientation (yaw or support-face change) and repose (both). Phase 3.5 ended with a planner (`a2rk`: Phase 2.10b candidate generator + world-model MPC with kinematic filter and orientation-first staged goals) at 61.4 % on tall fixtures; the tall fixtures are gone here, so every reference is re-run on the new scenes.

Three contributions are tested: (1) a tool/grasp/object/fixture-conditioned dynamics model trained on graph-guided low-fixture play (W36-G); (2) a geometry-aware learned-dynamics MPC with explicit, instrumented feasibility pre-filtering and a scene-geometry edge risk (MPC36); (3) downstream tool/grasp selection (universal-fixed, category-fixed, category-specialised, general shared selectors) evaluated on crossed outcome data.

## 1. What exactly is OURS? (Q1)
`ours36` (frozen 16:36, SELECTIONS_FREEZE_36.json, commit c7fa744e):
- **Observations**: measured object pose, tool pose in the gripper frame (T_GT of the selected grasp), fixture boxes from the manifest, robot joint state. No perception.
- **Attachment**: rigid attachment v2 at the selected grasp (drive lock, inertia floor 1e-3, gripper–tool collision masked) — the tool cannot slip in the hand; mount drift is measured and reported.
- **Goals**: staged joint goals — stage A scores orientation only until the orientation error is within 0.8 × tolerance, stage B the full pose, hysteresis back to A at 1.5 × tolerance.
- **Candidates**: Phase 2.10b primitive generator (contact-screw pushes/pivots on the object hull, memory/retry proposals) — unchanged.
- **Feasibility (MPC36, strict)**: geometry pre-score (deterministic, keeps 2.5 K proposals), workspace guard (3 cm margin), fixture sweep, inverse-kinematics walk; a stage that rejects everything returns no candidates and the robot holds for one decision (no silent `keep or cands` fallback). Every stage logs seen/rejected/kept counts (RESULTS_36.md §4).
- **Scoring**: CVaR over the 5-member ensemble of the goal error at the end of a 40-tick rollout (+ hold, z-risk, disagreement, time, tabu terms as in a2rk) **plus** w_edge36 = 1.0 × edge risk computed from the declared scene (object-lost radius 0.42 m and the TCP workspace box, each shrunk by 8 cm; the physical table edge at 1.0 m is a separate 10× term never reached here).
- **Dynamics model**: W36-G = GeomWM31 architecture (tool table 64 points, object 96 points + SDF planes, fixture nearest pairs + top height + gap), 5 members, width 512, 3,000 steps, seed 0, trained on the Phase 3.6 graph-guided (G0c continuation) play arm only: 437,632 charged ticks, 32 contexts (24 tools, 18 training targets, fixture categories none/wall/step/rail/block at 1.5–10 mm). Checkpoint sha 382eb340ccb6263c. The uniform-play twin W36-U (426,807 ticks, sha de9600d3a6c1abe3) is the matched control.
- **Not in OURS** (deferred, documented): contact feedback inside primitives (§4.5 of the instruction) — not implemented; lever/wedge secondary — not attempted; teacher play arm — not collected (Phase 3.5 gate 46/777 = 6 % < 50 %).

## 2. Does OURS beat frozen a2rk on fresh low-fixture tasks, and by which mechanism? (Q2)
PARTIAL (19:30): CORE36 common completed prefix 414 of 1,029 pairs (predeclared hash order): ours36 277 vs a2rk_ref 264 successes (30 wins / 17 losses, exact McNemar p = 0.079); by task family on these pairs: reposition 81 vs 77 (83), reorientation/yaw 35 vs 36 (40), reorientation/face 11 vs 15 (39), repose/yaw 28 vs 25 (45), repose/face 13 vs 8 (45, p = 0.06). Not a result until the prefix is final; updated hourly. Development evidence only (SMOKE36, 288 trials on 12 fresh scenes; not a result): planner change alone (ours36_w32) 127 vs 121 (p 0.29); object losses 68 → 37, workspace stops 22 → 3, timeouts 75 → 120; model change on top (ours36) 99 vs 97 of 212 pairs. Mechanism hypothesis from the dev taxonomy: the strict filter and edge risk convert losses into timeouts rather than into successes.

## 3. Does graph-guided collection help coverage, prediction, ranking or success at matched budget? (Q3)
Matched budget: U 426,807 vs G 437,632 charged ticks, 32 sessions each, same contexts and seeds. Held-out contact-window prediction (wmeval36, rotation error in degrees at horizons 1/5/10/20): W32 1.41/4.97/8.02/12.12; W36-U 1.38/4.52/7.15/11.00; W36-G 1.38/4.54/7.17/10.84. Low-fixture play data improves 10-step error by ≈ 0.9°; **G vs U: no difference** in prediction and a tie on dev task success (96 vs 96 of 208 pairs). Coverage (FINAL, 32 paired contexts, same seeds; results/phase_3_6/analysis/play_coverage_36.json): distinct contact-graph nodes G 554 vs U 418 (+4.25 per session, G > U in 27 of 32, Wilcoxon p < 0.001); settled face changes G 1,231 vs U 802 (+13.4 per session, G > U in 19, U > G in 9, p = 0.010). So graph guidance raises transition coverage as in Phase 2.13, but this coverage gain does not propagate to held-out prediction or to dev task success. CORE36-subset success (ours36 vs ours36_u): not run (ours36_u is evaluated on SMOKE36 only).

## 4. Do WM features improve within-task tool–grasp ranking beyond geometry and category priors? (Q4)
PENDING — CROSS_DEV36 labels (999 trials) and WM features under the frozen controller are being computed; selectors are fitted on CROSS_DEV36 only and tested once on CROSS_TEST36 (500 trials, untouched).

## 5. Universal vs category-fixed vs category-specialised vs general shared selector (Q5)
PENDING — DEPLOY36 (256 tasks, every arm executed on the same tasks; common-denominator reporting).

## 6. Bare gripper and low fixtures on paired tasks (Q6)
PENDING — FACTORIAL36 (tool/bare × fixture/none, paired by base trial, difference-of-differences with bootstrap).

## 7. Paper adaptations: what ran, how faithful, what coverage (Q7)
B1 PDDM optimizer (`pddm36`) and B2 kPAM 2.0-inspired contact-frame feedback (`kpam36`) are implemented and validated (BASELINES_36.md); B3 energy-informed guidance is documented only (estimator unavailable). Coverage PENDING: both run on the predeclared 180-trial CORE36 prefix (PDDM ≈ 4 min/trial), kPAM also on SMOKE36.

## 8. Remaining failures, completeness, resume (Q8)
See FAILURES_36.md (taxonomy per set and controller) and HANDOFF_36.md (running units, resume commands). Completed so far: manifests/splits, play U/G, W36-U/G, SMOKE36 for a2rk_ref and ours36_w32 (288 each). Partial: SMOKE36 ablations, CORE36 a2rk_ref. Pending: everything else listed in PLAN_36.md §5.
