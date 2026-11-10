# Phase 3.4 plan — world-model-guided tool, grasp and fixture selection

Written 2026-11-09 23:40 CET, before any Phase 3.4 experiment. Start 23:07, deadline 2026-11-10 11:07 CET (12 h). Assignment: `CLAUDE_INSTRUCTIONS_34.md`.
Sizes marked (≈) are resized from measured throughput at the pilot gate; every resize is logged in `RUN_LOG_34.md` before test outcomes exist.

## Question
Can the learned interaction dynamics model (W32, Phase 3.2), which already conditions on tool geometry, realized grasp transform and fixture
geometry, choose the manipulation resources for a task — which tool, which grasp on it, and whether/where to install one fixture — so that the
unchanged inner controller (Phase 3.3 `a1` = Phase 3.2 W32 + primitive MPC + `arc_tip` fix) succeeds more often than with one configuration chosen in
advance? Which of the three choices matters, alone and jointly?

## Starting point (verified in code, 23:07–23:40)
* Inner controller `a1` (`docs/cross_effector_wm_3_3/CONTROLLERS_33.json`): MPC33/MPC210 chain, 24 proposals (70 % rotation-following arcs with the
  `arc_tip` correction, rising pushes, twist-ranked geometric samples, memory/retry), IK walk filter, fixture sweep filter, W32 ensemble rollouts
  (5 members, CVaR 40 %), w_slip 0.3 (predicted relative tool motion, z-normalised in the pool), median force reflex 45 N, hold at 0.8 × tolerance.
  Its proposal cost is normalised **within** each proposal pool, so raw planner costs are not comparable across configurations (not used across them).
* W32 inputs: object pose/velocity, TCP pose/velocity, tool geometry table (by tool id), object geometry table, realized grasp `T_GT` (gripper→tool,
  4×4, `T_WT = T_WG · T_GT`), fixture boxes (centre, half extents, yaw). No category embedding. Trained on Phase 3.2 play: 15 objects × 17 tools.
* Evaluation protocol (eval33): physical acquisition of the requested grasp from the nest (≤ 2 attempts), transport to the ready pose, settle, then the
  controller for ≤ 600 actions; success = 30° / 3 cm (masked by goal type) held 3 settled ticks AND tool retained; drop / object lost / workspace stop end
  the episode. The realized `T_GT` is re-measured every decision (not new in 3.4).

## Decision problem
Task z = (object, start pose, goal, workspace). Configuration c = (t, g, f): tool, grasp (`T_GT_requested` from the Phase 3.2 bank), fixture (none or
one wall installed before the episode by the experimenter = external setup, cost reported separately, not executed by the robot).
Selected once before manipulation; no tool switching, regrasping or fixture moving.

## Catalog (CATALOG_34.json, frozen before the pilot)
* **Tools (4)**, geometrically diverse, all in W32 training: `043_phillips_screwdriver` (long thin), `048_hammer` (T head), `033_spatula` (flat blade),
  `025_mug` (bulky).
* **Grasps (2 per tool, balanced)** from the Phase 3.2 matrix grasps by a screening-only rule: grasp *a* = highest screening torque capacity among the
  handle-family grasps (T-/A-handle), grasp *b* = highest among the other families (T-/A-head, T-mid, exposing the other end or the middle); fallback
  second-best overall. No outcome data used.
* **Fixtures (3)**: `none`; `wall_px` = wall on the object's +x side (far from the robot); `wall_my` = wall on its −y side (away from the tool nest).
  One recipe (Phase 2.10 recipe units, in-domain bins of the W32 play pools): length 2.0 × object extent, height 1.0 × object height (clipped to
  3–10 cm), thickness 2 cm, gap 1 cm, no turn, centred, μ 0.6. Admissible when inside the fixture region, ≥ 5 mm from start and goal footprints, and
  for position goals the Phase 2.10b goal / corridor clearance. Inadmissible options are removed before selection and counted.
* 4 × 2 × 3 = **24 configurations** per task (fewer when a fixture option is inadmissible). Nested arms are sub-catalogs of this one.

## Tasks (MANIFEST_34.json)
New scenes (seeds disjoint from Phase 3.2/3.3) by the Phase 2.10b sampler, ≤ 1 fixture (CLAUDE.md), thin-box-upright goals excluded by the Phase 3.3
geometric rule (count reported). Objects (8, all seen in W32 play → **task generalisation only**, not category transfer): 036_wood_block,
061_foam_brick, 073-a_lego_duplo, BlackBlack_Nintendo_3DSXL, Schleich_African_Black_Rhino, COAST_GUARD_BOAT, Ecoforms_Plant_Container_QP_Turquoise,
Great_Dinos_Triceratops_Toy. Strata: reposition, yaw reorientation, face reorientation, joint pose (repose-yaw, repose-face).
* **Dev** (≈ 24 tasks, 3 per object, strata rotated so each stratum appears ≈ 6 times): crossed pilot, every admissible configuration executed.
* **Test** (≈ 96 tasks, 12 per object: 3 reposition, 3 yaw, 3 face, 2 repose-yaw, 1 repose-face): only the configurations chosen by the compared
  selectors are executed (an episode is identified by (task, configuration) and shared by every selector that picks it; the evaluator is
  deterministic given task and configuration, verified in Phase 3.3).
* **Transfer** (conditional, priority 5): objects never in W32 training (Phase 2.8 SPLIT_V3 test objects, previously evaluated in Phases 2.8–2.10).
* Scene eligibility is decided before any configuration runs: the start pose must settle (no drift) in a robot-free check.

## Selectors (all use the same inner controller a1)
* **Fixed (universal)**: the configuration with the highest dev success (ties: mean WM score). Also the reference (t0, g0, f0) of the arms.
* **Object-specific fixed**: per object, best dev configuration over its dev tasks (ties → universal). One mesh per object → "object-specific".
* **WM task-conditioned (ours)**: per task, the configuration with the best outer score J(z, c) (below) inside the arm's candidate set.
* **Eight arms**: Fixed, T, G, F, TG, TF, GF, TGF = WM selection inside nested sets around (t0, g0, f0); T uses each tool's reference grasp (the
  tool's grasp with higher dev success, ties by screening torque capacity).
* **Random**: uniform tool, then grasp, then admissible fixture (seeded by task id).
* **Geometry / screening**: same candidates, no learned dynamics: rank by reach (fraction of the controller's proposals that pass the IK walk and
  fixture sweep filters for that configuration), grasp screening load/torque capacity, and a fixture term (+cos between wall direction and the required
  tilt direction for goals that change the support face; −1 for a wall within 2 cm of the start-to-goal corridor; 0 otherwise). Weights fixed now
  (equal, z-scored within the task's candidates), never fit on outcomes.
* **Hindsight oracle**: dev crossed matrix only (labelled optimistic: chosen and scored on the same runs).

## Outer score J(z, c) (comparable across configurations; lower = better)
For each configuration the scoring worker imagines the post-transport state: robot at the ready pose (START_QPOS), tool at the **screening** realized
grasp of the bank (`T_GT_after_lift` from independent Phase 3.2 screening, never from test executions), object resting at the start, fixture installed.
It runs the frozen controller's own first decision (same proposal generator, filters and pool-normalised choice) and re-rolls the chosen proposal with
W32 plus a 15-tick release/settle tail. Score components (fixed physical scales):
* e = masked normalised goal error at the end of the settle tail, per ensemble member: geodesic/30° + planar COM error/3 cm;
* J = mean_m(e) + 0.5 · std_m(e) + 0.2 · predicted tool slip (mm / 5 mm) + acquisition risk (0 for all catalog grasps: all passed screening; reported).
Variants declared now and compared on dev only by within-task ranking quality: J1 (above), J0 (ensemble mean only), Jmin (best proposal of the pool
instead of the controller's choice), J2 (two-primitive: plan again from the predicted end state, score the second primitive's end) if implemented by the
pilot gate. The variant with the best dev within-task AUC is frozen for test before any test outcome exists.

## Hypotheses, metrics, decisions
Primary metric: **end-to-end success / requested eligible task scenes** (acquisition failure, transport drop, configuration-caused drift, tool drop,
object loss, timeout, workspace stop = failure). Secondary: manipulation-conditional success (denominator stated), strict 15° / 1.5 cm success.
* **H1 (confirmatory)**: WM TGF selection > universal fixed configuration on test. Paired McNemar exact, two-sided.
* **H2 (confirmatory)**: WM TGF selection > geometry/screening selector on test. Paired McNemar exact, two-sided.
  Holm correction over {H1, H2} at α = 0.05. Effect sizes with paired bootstrap 95 % intervals (task resampling) and object-clustered intervals.
* H3 (exploratory): interactions I_TG = S_TG − S_T − S_G + S_Fixed (and TF, GF) with bootstrap intervals.
* H4 (exploratory): object-specific fixed vs universal fixed vs WM per stratum and per object.
* H5 (conditional): transfer to objects outside W32 training.
Diagnostics on dev: selection opportunity (hindsight best − fixed), within-task ranking AUC of J vs outcome, execution ceiling (tasks where no
configuration succeeds), score-vs-success calibration curve. Test sample sizes are declared at the freeze; no stopping on significance.

## Execution and integrity
All jobs via `scripts/guard` (bdex.slice 18 GB / 16 cores), ≤ 16 workers, atomic per-(task, configuration) records, resume rebuilds pending work from
disk. Source snapshot per run recorded (commit). No Phase 3.2/3.3 record or definition is modified. Chrome is not opened during the run (user); the
page is built locally and published once at the end when no job runs.

## Schedule (relative to 23:07)
0:00–0:45 inspect, plan · 0:45–2:15 catalog, manifest, scorer, executor, selectors, smoke + kill test · 2:15–4:00 crossed dev pilot (and test scoring)
· 4:00–4:30 freeze (score variant, reference config, test sizes) · 4:30–8:30 test arms, then transfer · 8:30–10:00 analysis + mosaics ·
10:00–12:00 report, page, QA, handoff.


## Freeze (2026-11-10 02:07 CET, before any test outcome was read)
* Dev crossed matrix complete: 32 task rows. Hindsight oracle 87.5 %, best single configuration in hindsight 043_phillips_screwdriver|014|wall_my 59.4 % (in-sample), mean configuration 51.8 %, tasks with no successful configuration 4.
* **Frozen outer-score variant: `J2+ar`** (declared rule: highest pair-weighted within-task dev AUC). Dev ranking (pair-weighted AUC / mean AUC / top-1): J2+ar 0.583 / 0.632 / 50 %; J2+a 0.580 / 0.631 / 56 %; J2m+a 0.565 / 0.621 / 53 %; J0+a 0.560 / 0.595 / 59 %; J1+ar 0.558 / 0.587 / 59 %; J2 0.555 / 0.595 / 53 %; J1+a 0.551 / 0.581 / 59 %; Jmin+a 0.548 / 0.580 / 53 %; J0 0.547 / 0.576 / 59 %; R+a 0.546 / 0.559 / 47 %; Jmin 0.541 / 0.561 / 53 %; J2m 0.539 / 0.585 / 53 %; J1 0.535 / 0.561 / 59 %.
* Retention model (variants '+ar', 'R+a'): P(drop) = sigmoid(-2.800 + 0.392 × predicted slip mm), 633 dev episodes with a manipulation phase (acquisition succeeded), 75 drops.
* Universal fixed configuration (dev-chosen, also the reference of the arms): **043_phillips_screwdriver|014|wall_my** (dev success 59.4 %). Reference grasp per tool: 043_phillips_screwdriver 127, 048_hammer 068, 033_spatula 087, 025_mug 037.
* Object-specific fixed (dev): {"036_wood_block": "033_spatula|087|wall_my", "061_foam_brick": "048_hammer|123|none", "073-a_lego_duplo": "043_phillips_screwdriver|127|wall_px", "BlackBlack_Nintendo_3DSXL": "025_mug|037|wall_my", "COAST_GUARD_BOAT": "033_spatula|087|wall_my", "Ecoforms_Plant_Container_QP_Turquoise": "025_mug|037|wall_my", "Great_Dinos_Triceratops_Toy": "043_phillips_screwdriver|014|wall_my", "Schleich_African_Black_Rhino": "043_phillips_screwdriver|014|wall_my"}. Task-type-specific fixed (dev): {"face": "033_spatula|009|wall_my", "pos": "043_phillips_screwdriver|014|wall_my", "pose_yaw": "048_hammer|068|wall_my", "yaw": "025_mug|037|wall_my"}.
* WM-chosen universal configuration (lowest mean frozen score over dev tasks): 025_mug|037|none; WM-chosen object-specific: {"036_wood_block": "043_phillips_screwdriver|014|wall_px", "061_foam_brick": "025_mug|037|none", "073-a_lego_duplo": "025_mug|037|none", "BlackBlack_Nintendo_3DSXL": "025_mug|037|wall_my", "COAST_GUARD_BOAT": "025_mug|037|wall_my", "Ecoforms_Plant_Container_QP_Turquoise": "025_mug|037|wall_my", "Great_Dinos_Triceratops_Toy": "025_mug|037|none", "Schleich_African_Black_Rhino": "043_phillips_screwdriver|014|none"}.
* Test sample sizes (declared now, not changed on results): block A 96 tasks × every selector; block B 96 tasks × primary set {universal fixed, random, geometry, WM TGF}; H1 and H2 on A + B (192 tasks), Holm over {H1, H2}; decomposition / specialisation tables on block A. Transfer (22 tasks, primary set) only after block B if time allows. Seed-1 dev replicate (repeatability) after block B.
