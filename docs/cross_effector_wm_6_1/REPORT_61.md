# Phase 6.1 report: layered, label-complete data collection (living document)

Updated: 2026-11-28 21:55 CET. Status: **collecting** (since 02:29). Plan: EXECUTION_61.md; decisions: DECISIONS_61.md; chronology:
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
| 12:25 | 118 647 | 100 | 474 (all cells >= 41) | policy D26 since 11:10 |
| 13:1x | about 129 000 | **layer 100 complete** (569 active cells; snapshot L100) | 569 | milestone model D61_L100 training |
| 13:25 | 130 900 | 200 | 256 | |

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
Second check D61_c1 (10:35; 101 430 samples from 563 cells, validation 4 252, 12 147 steps; 10 in-domain trials rerun after a fixture-table
KeyError during the D26 rebuild; the route mixes the old and the new fixture set): in-domain 12/33, unseen pair 6/13, unseen tool 7/15, unseen
object 5/13, held-out physics 6/11. Level with D61_c0 at twice the data; with 11-33 trials per suite neither direction is resolved.
Milestone check D61_L100 (13:11; exactly 100 transitions per cell, about 57 k samples, 569 cells; new fixture set): in-domain 10/33
(reorient 3/11, reposition 6/12, repose 1/10), unseen pair 5/13, unseen tool 5/15, unseen object 6/13, held-out physics 5/11. All three
checks are at about 30-45 % and within sampling noise of each other. To separate model from task / candidate limits, the privileged
simulator planner runs once on the same 94 trials (SIM_D26, scripts/v61/simroute61.py).
Ceiling (privileged simulator planner, SIM_D26, same 94 trials, 13:56-15:5x): in-domain 19/33, unseen pair 11/13, unseen tool 11/15,
unseen object 8/13, held-out physics 7/11 -- 56/85 (66 %) vs D61_L100 31/85 (36 %), losses 2 vs 11. By task the learned model is closest to
the ceiling on repositioning (in-domain 6/12 vs 9/12) and furthest on reorientation and repose (in-domain 3/11 vs 5/11 and 1/10 vs 5/10;
unseen tool reorientation 0/6 vs 4/6). Reading: (i) the model, not only the task or the candidate set, limits success -- about 30 points of
headroom, concentrated on face-change tasks; (ii) the ceiling itself is moderate on these scenes, so part of the failures come from the
primitives / candidates. Note: 6 in-domain test trials use 2 cells later deactivated as unreachable grasps (005g0_T02, 054g0_T02; ceiling
1/6); the route is kept fixed for comparability across the data-size curve.
Milestone check D61_L200 (16:26; exactly 200 transitions per cell, 569 cells): in-domain 11/33, unseen pair 7/13, unseen tool 8/15,
unseen object 4/13, held-out physics 6/11 -- 36/85 (42 %), losses 6, vs D61_L100 31/85 (36 %), losses 11, on the same trials. Paired:
L200 succeeds where L100 fails on 7 trials, the reverse on 2 (two-sided sign test p = 0.18, not significant). Ceiling 56/85.
Milestone check D61_L300 (19:33; exactly 300 transitions per cell; 3 trials killed under memory pressure during video rendering were
rerun 21:38): 37/85 valid trials (44 %), losses 4, vs D61_L200 36/85 (42 %, losses 6) and D61_L100 31/85 (36 %, losses 11). Paired against
D61_L100 on the 85 common trials: 8 L300-only successes, 2 L100-only (two-sided sign test p = 0.11). In-domain 12/33; face-change
tasks remain far below the ceiling.
Table: results/phase_6_1/checks/checks.md.

## 5. Open items

Bare gripper; videos at about 10 h (scripts ready: data overview, MPC routes, world-model error); composition steering
toward 25 % rare transitions.
