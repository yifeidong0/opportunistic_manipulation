# Phase 3.4 method — configuration selection outside a common controller

Updated 2026-11-10 06:17 CET. Status: **implemented, frozen at 02:07 and evaluated** (results in RESULTS_34.md / REPORT_34.md).

## Pipeline (one task)
```
task z (object mesh, start pose, goal, workspace)          catalog (4 tools x 2 grasps x {none, wall +x, wall -y})
        |                                                        | geometric admissibility (fixture region, 5 mm from start/goal
        |                                                        | footprints, position-goal clearance) -> candidate set C(z)
        v                                                        v
  SELECTOR (once, before manipulation) ---- chooses c = (tool, grasp, fixture) in C(z) (or in a nested arm subset)
        |   fixed / object-fixed / task-type-fixed: dev lookup table;  random: seeded;  geometry: reach + screening + fixture term;
        |   WM (ours): outer score J(z, c) from W32 imagination of the controller's first decision (below)
        v
  EXECUTOR (same for every selector): fixture installed (external setup) -> physical acquisition of the grasp from the nest (<= 2 attempts)
        -> transport to the ready pose -> settle -> inner controller a1 for <= 600 actions -> success / failure record
```
Code: `scripts/v34/build34.py` (catalog, manifest, split), `score34.py` (WM scorer), `select34.py` + `lib34.py` (selectors), `eval34.py`
(executor = `scripts/v33/eval33.run_pair`, unchanged), `analyze34.py` + `stats34.py` (tables), `video34.py` / `mosaic34.py` / `stack34.sh` (videos).

## Inner controller (unchanged from Phase 3.3, `a1`)
Primitive MPC over 24 proposals per decision (70 % rotation-following arcs about a support pivot with the `arc_tip` correction, rising pushes,
twist-ranked geometric samples, episodic memory and bounded retries), IK walk filter (the arm's own IK along the path), tool-body sweep against
fixture boxes, W32 ensemble rollouts (5 members, worst-40 % CVaR) of each proposal from its post-navigation pose, cost normalised within the pool
(+0.3 × z-scored predicted relative tool motion, +0.3 × z-scored travel time), median force reflex at 45 N, hold within 0.8 × tolerance.
Measured realized grasp `T_GT` is refreshed every decision (existing behaviour). Success: masked 30° / 3 cm held for 3 settled ticks and tool retained.

## World model (unchanged): W32
GeomWM31 ensemble (5 × MLP width 512, depth 3) trained on Phase 3.2 play (15 objects × 17 tools, 12,415 episodes, 619k ticks). State: object COM
pose and velocity, TCP pose and velocity, tool geometry table (by tool id), object geometry table, realized grasp transform `T_GT`, fixture boxes.
Predicts per tick object motion, TCP-relative tool pose (slip), contact probability, force proxy. No category embedding; tool id only indexes geometry.
Two catalog grasps belong to families held out of W32's play data in Phase 3.2: spatula `:009` (T-mid) and mug `:012` (T-handle).

## Outer score J(z, c) (selection; comparable across configurations)
1. Imagined post-transport state for c: robot at START_QPOS (ready pose), tool at the bank's **screening** realized grasp `T_GT_after_lift`
   (independent Phase 3.2 screening — never a Phase 3.4 execution), object at rest at its start (robot-free settle in the simulator, 45 ticks),
   fixture boxes of c installed in the planner's scene geometry and in W32's fixture slot.
2. The frozen controller's first decision on that state (same code path as execution, rng seeded by the episode id; rep r adds 7919 r).
3. The chosen proposal is re-rolled by W32 with a 15-tick release tail (tool backs off 5 cm, up 3 cm): per ensemble member the masked
   normalised goal error e_m = geodesic / 30° + planar COM error / 3 cm at the end.
4. Variants (chosen on dev by within-task ranking AUC before test): J0 = mean_m e; **J1 = mean_m e + 0.5 std_m e + 0.2 × slip_mm / 5**;
   Jmin = best proposal of the pool at the primitive end (no tail); J2 / J2m = same as J1 / J0 after a second imagined decision from the predicted
   ensemble-mean end state (contacts cleared; if the predicted state is within the hold band the first value is kept).
Compute: ≈ 2–2.5 s per configuration and decision on one CPU core (≈ 1–4 min per task for 8–24 configurations with depth 2).

## Selectors
See PLAN_34.md. Nested arms around the universal fixed configuration (t0, g0, f0): T (tools, each with its dev reference grasp), G (grasps of t0),
F (fixture options), TG, TF, GF, TGF; an inadmissible fixture falls back to none. Sequential WM: tool (ref grasp, f0) → grasp → fixture (9 scored
configurations vs 24 for joint). Geometry/screening: z(reach fraction of the controller's proposals passing IK + sweep) + z(−worst transport slip from
screening) + cos(wall direction, required tip direction) for support-changing goals. Random: seeded uniform tool → grasp → admissible fixture.

## What changed since Phase 3.3
Nothing inside the controller or the world model. New: configuration catalog, task manifests with per-option fixture admissibility, the imagined-
state scorer and outer score, selectors, the per-(task, configuration) execution records shared across selectors.

## Frozen selector (02:07, before any test outcome)
* **Outer score `J2+ar`** (chosen by the declared rule: highest pair-weighted within-task AUC on the complete dev matrix, 0.583):
  J = p_acq(g) · p_keep(slip) · J2 + (1 − p_acq · p_keep) · e0, with
  J2 = mean_m e + 0.5 · std_m e + 0.2 · (slip₁ + slip₂) / 5 mm evaluated after the **second** imagined controller decision (ensemble-mean state after the
  first decision, contacts cleared; if that state is already inside the hold band the first value is kept), e = masked normalised goal error
  (geodesic / 30° + planar COM error / 3 cm) at the end of the 15-tick release tail, e0 = start error;
  p_acq(g) = acquisition + transport prior of grasp g from 12 Phase 3.3 records each (ACQ_PRIOR_34.json; spatula :009 0.50, hammer :123 0.86, others 0.93);
  p_keep(slip) = 1 − sigmoid(-2.800 + 0.392 · slip_mm) fitted on the 633 dev episodes with a manipulation phase (RET_34.json).
* **Dev-chosen fixed configurations:** universal = screwdriver :014 (T-mid) + wall −y; reference grasps: screwdriver 127, hammer 068, spatula 087, mug 037; per object
  and per task type: CONTROLLERS_34.json. **WM-chosen universal** (lowest mean frozen score over dev tasks) = mug :037, no wall.
* **Execution sets:** block A every selector; block B the primary set (universal fixed, random, geometry, WM TGF); transfer the primary set.
