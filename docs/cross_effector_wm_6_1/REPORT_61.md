# Phase 6.1 report: layered, label-complete data collection (living document)

Updated: 2026-11-28 07:25 CET. Status: **collecting** (since 02:29). Plan: EXECUTION_61.md; decisions: DECISIONS_61.md; chronology:
RUN_LOG_61.md; resume: HANDOFF_61.md. Numbers below are copied from results/phase_6_1/{state,datacard}.json at the update time.

## 1. What is being built

One dataset that later phases (6.2, 6.3) can reuse for every paper experiment without new collection: a robot arm holds a tool (rigidly
attached at a physically screened stable grasp) and pushes, pivots, flips and slides a target object on a table that has zero or one fixture.
A privileged simulator teacher plans with the Phase 5.6 controller and simulates every candidate primitive of every decision; each simulated
candidate is stored as one **transition** with its complete per-tick history (0.1 s ticks: robot joints, object / TCP / tool pose and twist,
contact points, normals and impulses of the tool, table and fixture pairs with their contact modes, planned and executed command, executor
phase) and its terminal outcome (settled pose, support face, loss), plus the scene variant (fixture kind and pose, friction of object / table /
tool / fixture, object mass) and split labels. The same transitions train both per-tick world models and primitive outcome models.

| Item | Value |
|---|---|
| Training tools | 14 (apple, banana, scissors, fork, Phillips screwdriver, tennis ball, softball, tomato soup can, pear, mug, cracker box, Lego Duplo 073-b, sponge, mustard bottle); bare gripper deferred (D9) |
| Grasps | 5 stable grasps per tool (sampling + simulated acquire / hold / shake test, ACRONYM-style; D2, D10 exceptions: banana 4 unverified, cracker box 3) |
| Training objects | 10 (wood block, foam brick, Lego Duplo 073-a, coast guard boat, Thomas train, plant container, rhino, triceratops, fish toothbrush holder, Nintendo 3DS XL box) |
| Test tools / objects | 8 / 8 (EXECUTION_61 §2; X06 = bunny rattle, D16) |
| Cells | 603 training (tool, grasp, object); 14 held-out tool-object pairs (unseen combination) |
| Fixtures | rail 10 mm, rail 20 mm, step 8 mm, wall 40 mm, or none (5 %); random pose per root |
| Physics | per root: density 150-1000 kg/m3, friction object 0.35-0.90, table 0.40-0.80, tool 0.40-0.90, fixture 0.35-0.90; held-out corner (object friction > 0.8 and density > 700) never in training |
| Milestones | 100 / 200 / 500 / 1 000 / 1 500 / 2 000 transitions per cell, layered (all cells reach a layer before any cell goes beyond it) |

## 2. Progress (live)

| Time | Transitions (finished jobs) | Layer | Cells at layer | Composition (common / mid / rare) |
|---|---|---|---|---|
| 02:35 | 911 | 100 | 1 | - |
| 02:47 | 3 011 | 100 | 13 | 70.5 / 20.0 / 9.5 % |
| 03:00 | 4 684 | 100 | 23 | 70.1 / 19.2 / 10.6 % (pool tilted at 02:58, D17) |
| 03:25 | 9 229 | 100 | 33 | 67.5 / 18.5 / 14.0 % |
| 03:55 | 14 692 | 100 | 48 | 67.6 / 17.5 / 14.9 % (sources teacher 0.35, fixture 0.29, edge 0.16, coverage 0.20) |
| 04:25 | 21 537 | 100 | 68 | 68.4 / 16.5 / 15.1 % (steering redirected, D19) |
| 04:55 | 25 733 (28 969 incl. running jobs) | 100 | 80 | 67.4 / 15.9 / 16.7 % |
| 05:55 | 41 055 | 100 | 112 | - (2-root jobs, D20) |
| 07:25 | 58 259 | 100 | 175 | 68.6 / 15.6 / 15.8 % |

Throughput: about 10 k transitions per hour with 18 single-thread workers (CPU-bound; 3.6 s of worker time per transition). Projection: layer
100 at about 08:30, 200 at about 14:30, 500 about 1.5 days, 1 000 about 2.5 days, 2 000 about 5 days (all 603 cells).

## 3. Data quality checks

- **Labels**: every transition has its per-tick arrays (verified on the smoke roots: qpos, cube p / q / v / w, tcp p / q / v / w, tool p / q /
  v / w, contact tokens, aggregated impulses, contact modes, executed action, phase, primitive time) and full-precision action parameters
  (registry/transition.jsonl).
- **Replay** (D18): kinematic replay of the logged states is exact (used for videos and as training targets). Dynamic re-simulation from the
  decision snapshot with full-precision parameters: same landing face in 29/30 random transitions, within 3 deg and 1.5 cm in 16/30 (median
  2.4 deg, 0.14 cm; table pivots 2/8). Re-running the same snapshot twice in one environment also differs on contact-rich primitives (up to
  82 deg), so the simulator is not bit-deterministic across state restores; outcome labels are samples of a stochastic outcome.
- **Goal validity**: goals intersecting the fixture (2 cm clearance), off the table, outside the workspace or not statically stable are redrawn
  or marked invalid (D11).

## 4. Periodic model checks

Default model: outcome DiT + PointNet (object, tool with grasp, fixture), trained on all data at each check; Ours 5.6 controller on a fixed
test route (in-domain, unseen tool-object pair, unseen tool, unseen object, held-out physics).

First check D61_c0 (06:12; 46 288 outcome samples from 187 cells; the 12 in-domain repose trials skipped by a unit-name bug were rerun at
06:56): in-domain 13/30, unseen tool-object pair 5/13, unseen tool 6/11 (3 lost), unseen object 5/13, held-out physics 6/11; invalid goals
(excluded, counted) 6 / 1 / 5 / 3 / 1. 11-30 trials per suite: progress indicators, not results.
Table: results/phase_6_1/checks/checks.md.

## 5. Open items

Bare gripper; videos at about 10 h (scripts ready: data overview, MPC routes, world-model error); composition steering
toward 25 % rare transitions.
