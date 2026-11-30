# Phase 6.1 report: layered, label-complete data collection (living document)

Updated: 2026-11-30 07:55 CET. Status: **collecting** (since 02:29). Plan: EXECUTION_61.md; decisions: DECISIONS_61.md; chronology:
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
| 16:25 | 176 393 | **layer 200 complete** (snapshot L200) | 569 | |
| 19:32 | about 228 000 | **layer 300 complete** (snapshot L300) | 569 | |
| 11-29 03:25 | 338 056 | **layer 500 complete** (snapshot L500) | 569 | milestone check D61_L500 |
| 11-30 00:17 | 680 027 | **layer 1000 complete** (snapshot L1000; all 603 cells incl. the 34 re-enabled for v3) | 603 | laptop checks moved to the workstation (D30) |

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
Milestone check D61_L500 (11-29 03:27; exactly 500 transitions per cell, 281 895 samples, 33 982 steps): 33/85 valid trials (39 %),
losses 7; in-domain 11/33 (reorient 2/11, reposition 7/12, repose 2/10). Data-size curve on the same 85 trials: 100 -> 31, 200 -> 36,
300 -> 37, 500 -> 33 (losses 11, 6, 4, 7); paired L500 vs L300: 5 vs 9 discordant (p = 0.42), L500 vs L100: 8 vs 6 (p = 0.79). Reading:
closed-loop success has plateaued at about 36-44 % from 200 transitions per cell, well below the privileged simulator planner (56/85).
More data of the same kind does not close the gap so far. Offline prediction quality per milestone (face-change AUROC, rotation / COM
error on common validation rows) was not logged and is the next diagnostic, to separate a model-accuracy plateau from a planner /
candidate limit. With n = 85 trials, differences of 4-5 successes are within noise.
Table: results/phase_6_1/checks/checks.md.

### Collection v3 on the laptop (from 11-29 11:39, D30 / D31)

Measured 12:25: the 34 cells switched off under D26 (low yield: < 30 transitions in 12 roots; mostly tomato soup can, sponge, softball,
apple, mug grasps against low objects) were re-enabled for v3 at 11:57. Within 30 min, 30 of them gained data: 28 / 34 already hold
>= 100 transitions (e.g. tomato soup can grasps 0 -> 81-338 transitions from 2-6 v3 roots each); 4 cells (005g4_T04, 005g2_T04, 026g4_T05,
026g1_T07) had no v3 transition after 2 roots each (too early to judge; the DW5 rule decides). First 22 ordinary v3 jobs: 64 % of roots
with a valid goal (D26: 81 %), 124 transitions per job (D26: 88). This supports the workstation's A/B indication that v3 makes bulky-tool x
low-object pairs usable; whether v3 raises the privileged-planner ceiling or model success is not measured yet.

Workstation result (WORKSTATION_61.md, final 11-29 17:33; frozen TEST4_61, 98 scored trials, 48 decisions; all models trained on the
workstation L1200 snapshot = v1 + v2 data): with the v3 candidate generator at control time the privileged simulator ceiling rises from
57/98 (v2 generator) to 82/98, and the outcome DiT from 41/98 to 58/98 (repose 2 -> 8 of 25, ceiling 9 -> 18). With the v3 controller the
outcome DiT is the best learned model (58/98) ahead of the outcome ensemble MLP 52, per-step DiT 48 and per-step MLP 47 (DiT vs per-step MLP
16 vs 5 discordant, p = 0.027; other model pairs not significant). Whether v3 *data* improve the models is pending (data-version comparison at
300 k v3 transitions on the workstation).

Workstation data-version comparison (final 11-30 01:42; WORKSTATION_61.md): outcome DiT trained on 299 974 v2 or 299 974 v3 transitions
(identical per-cell quotas, 581 cells), TEST4_61, 98 scored trials: v3 data + v3 controller 55/98 (losses 6) vs v2 data + v2 controller
40/98 (losses 11), paired 24 vs 9 (p = 0.014); privileged v3 ceiling 82/98. Data and controller change together, so the effect of v3 data
alone is not separated; the 300k v3-data model is level with the 680k v1 + v2 model under the v3 controller (58/98; 6 vs 9, p = 0.61).

Laptop data composition (11-30 04:3x, scripts/v61/compose61.py -> results/phase_6_1/compose61.json): 756 931 transitions, D26 / v1 455 074
(60 %), v3 301 539 (40 %); tool-object contact 82.6 % (D26) / 85.4 % (v3). Families: table pivot 47.6 %, slide 20.2 %, yaw arc 11.3 %, poke
8.4 %, seat 6.3 %, edge flip 3.6 %, fixture pivot 2.6 %. Measured outcomes: yaw >= 20 deg 28.2 %, refine 5-20 deg 28.0 %, tilt that falls
back 13.8 %, face change 13.6 % (102 753), small push 13.6 %, no motion 2.5 %, pure push 0.3 %; the outcome mix of v3 equals D26 within
0.3 pp although its family mix shifted to seats and edge flips. Data-card classes common / mid / rare 69 / 14 / 16 % vs target 50 / 25 / 25
(rebalanced at training time, D21). Per cell 1 124-1 598 transitions (CV 0.08); v3 per cell median 455.

Workstation offline prediction error, v3 vs v2 data at matched size (final 11-30 07:25; WORKSTATION_61.md, results on the workstation
results/phase_6_1/evalood/): outcome DiT on 854 110 v3 vs 854 113 v2 samples, scored on in-domain validation and OOD transitions. The two
are level overall with mixed small differences: v3 better on OOD objects (face-change AUROC 0.69 vs 0.61) and on face-change rotation
error for OOD tools (33.5 vs 42.7 deg); v2 slightly better on in-domain v1 / v2 validation rows (rotation 16.3 vs 17.1 deg). No sample-size
or significance analysis beyond the workstation tables.

### Offline accuracy of the milestone models (11-29 07:31, scripts/v61/evalwm61.py)

All four milestone models and a no-motion baseline, scored on the same 11 428 unseen validation transitions (train61 split
sha256(cell|task|root) % 32 == 7, which no milestone model trained on; 1 508 face changes, 180 object losses; 139 of the 569 cells have
validation roots, because one root yields many transitions). 8 DDIM samples x 10 steps, seed 0, as in planning. "Representative" = the
sample the planner reports (closest to the sample mean). Full table: results/phase_6_1/evalwm/summary.md.

| Model (training samples) | Face-change AUROC | Rep. face recall / precision | Rotation error, median (deg) | ... face-change rows | ... other rows | COM error, median (cm) | Best of 8, rotation (deg) | Loss AUROC |
|---|---|---|---|---|---|---|---|---|
| No motion | 0.50 | 0 / - | 22.0 | 87.7 | 17.8 | 4.67 | - | 0.50 |
| 100 / cell (54 k) | 0.805 | 0.39 / 0.55 | 21.7 | 61.7 | 19.0 | 3.11 | 7.7 | 0.80 |
| 200 / cell (109 k) | 0.854 | 0.46 / 0.60 | 20.0 | 55.2 | 17.9 | 2.94 | 7.1 | 0.88 |
| 300 / cell (163 k) | 0.858 | 0.49 / 0.59 | 18.7 | 52.5 | 16.9 | 2.76 | 6.5 | 0.85 |
| 500 / cell (272 k) | 0.873 | 0.51 / 0.60 | 17.4 | 47.8 | 15.6 | 2.51 | 5.8 | 0.82 |
| all data, check D61_c2 (408 k) | 0.881 | 0.52 / 0.62 | 17.2 | 48.0 | - | 2.47 | 5.8 | 0.90 |

Findings. (i) Offline prediction keeps improving with data on every pose / face metric (face AUROC 0.805 -> 0.873, face-change rotation
error 61.7 -> 47.8 deg, best-of-8 rotation 7.7 -> 5.8 deg), while closed-loop success stays flat (31 / 36 / 37 / 33 of 85): the
plateau is not a model-accuracy plateau. As in Phase 3.11b, better prediction does not reach the closed loop; the limit lies in how
predictions are turned into decisions (ranking under the cost, candidate set, execution). (ii) In absolute terms the representative
prediction is still weak: it recovers half of the face changes (recall 0.51, precision 0.60), and on transitions without a face change its
rotation error (15.6 deg) is only slightly better than standing still (17.8 deg). The 8 samples cover the outcome much better (best of 8
5.8 deg). Note (correction 11-29 08:4x): the planner does not rank by the representative pose -- it ranks by the expected hinge cost over
all 8 samples plus 180 x p(loss) (mpc57sd --sel-cost hinge) -- so representative-pose errors do not directly measure decision quality;
decision regret does. The uncalibrated loss probability (iii) does enter the ranking directly. (iii) The loss head ranks losses (AUROC
0.80-0.88, best at 200 / cell) but is not calibrated: its Brier score (0.0145-0.016) is no better than always predicting "not lost" (0.0158).
Next diagnostic (proposed): decision regret on frozen candidate sets -- the same decision states ranked by the simulator and by each
milestone model -- to measure whether the accuracy gain changes the chosen skill.

Periodic check D61_c2 (11-29 08:59; all data, 408 145 training samples, 40 000 steps): closed loop 30/85 (35 %), losses 9 (in-domain 9/33,
unseen combination 8/13, OOD tool 4/15, OOD object 4/13, OOD physics 5/11); paired vs D61_L500 6 vs 9 discordant (p = 0.61). Offline it is
level with or slightly better than L500 (face AUROC 0.881, loss AUROC 0.90). Closed-loop success across 300 / 500 / all data: 37 / 33 / 30 of
85, losses 4 / 7 / 9 -- each step within noise, but the direction is not upward while offline accuracy is. Possible contributors to test
in 6.2 (not established): the step cap (40 000 steps means fewer passes per sample as data grows: 32 epochs at L500, 25 at c2), the
D26 data mix (more fixture / edge flips later in the collection), and the one-skill greedy planner.

Planner horizon (checked in scripts/v57/mpc57sd.py, 11-29): greedy receding horizon of ONE skill. Each decision scores candidate skills by
the predicted settled pose after that single skill against the final goal; multi-skill behaviour comes only from hand-designed staging in
the cost (route choice table / fixture / edge with a preparation-progress bonus, orientation-first position weight 0.25, hinge tolerances).
Multi-skill lookahead exists only as the privileged diagnostic arm sim2 (two skills, simulator). Candidate Phase 6.2 test: sim2 vs sim
(privileged) on the test route -- if two-skill lookahead gains clearly, add a learned two-skill lookahead (chain predicted end states).


## 5. Open items

Bare gripper; videos at about 10 h (scripts ready: data overview, MPC routes, world-model error); composition steering
toward 25 % rare transitions.
