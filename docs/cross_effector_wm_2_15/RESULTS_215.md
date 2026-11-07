# Phase 2.15 results — environment-constraint tipping primitive and a from-scratch pipeline on the Phase 2.10b official benchmark

Updated 2026-11-07 13:44 CET. **Status: PARTIAL — benchmark running: ours215c 800/1,080 main trials; face-strata variants r1_wedge 154, ours215c_wedgeforce 62 (Phase 2.15b: ours215c_pom215 48, ours215c_wmonly 21); interim numbers are not decisions.** Built by `scripts/v215/page215.py` from `results/phase_2_15/summary_play.json`, `wm_err/ood.json`, `bench.json` (commit 0d5baf0, design sha 5d587999c814). Plan: `PLAN_215.md`; decisions: `DECISIONS_215.md`; failures: `FAILURES_215.md`; handoff: `HANDOFF_215.md`. Benchmark progress: ours215c: 802/1080 trials recorded; ours215c_nowedge: 90/1080 trials recorded; r1_wedge: 155/1080 trials recorded; ours215c_wedgeforce: 63/1080 trials recorded; ours215c_pom215: 49/1080 trials recorded; ours215c_wmonly: 21/1080 trials recorded.

## Verdict
_Written after every result of the phase is seen (pending)._

## What is being tested
**The primitive.** A held tool pushes the target object's side into a nearby fixture (a step or a wall) so that the constraint, not the tool, turns the object: the fixture blocks the object's far bottom edge, the push above the centre of mass produces a moment about that edge, and the push depth sets how far the object rotates. It is expressed in the generic contact-screw parameterisation of Phase 2.2 (`play/wedge215.py`): **wedge push** (object not yet against the fixture: a horizontal push on the face looking away from the fixture, in the upper half of the object, 4–16 cm past the constraint) and **wedge arc** (object against the fixture: a rotation-following contact about the fixture edge, 30–100°, sign chosen so that the centre of mass moves over the constrained edge). It is drawn only when a fixture is within 25 cm; it is one more family in the proposal mixture (play: 40 % of the pool when a fixture is in reach; planner: 30 % of the proposals when the goal needs a support-face change). Nothing branches on object, tool or fixture names.

**H1 (play):** with the wedge family, goal-free play produces more tool-induced settled face changes, in particular from flat rest states, than the same play without it (paired, same scenes). **H2 (benchmark):** a pipeline rebuilt from scratch — wedge-biased play → world model trained from scratch → reachability model V → planner with V pre-rank, hold, graph cache and the wedge quota — raises closed-loop success on the Phase 2.10b official matrix over the best previous controller (r1_m3h, 64.9 %), in particular on the support-face strata (30.7 % and 9.2 %). User target: 80 %.

**Design** (`DESIGN_215.json`, frozen 06:43 before any run): 60 play contexts = the 15 training tools × 4 training objects each (21 objects of the Phase 2.8 split v3), fixture families none / straight wall / low step / turned wall cycled (15 contexts each), 16,000 charged simulator ticks per context, 12 decisions per scene, K = 8 labelled branches per decision. Wave 1: G0cw (Phase 2.13 local continuation rule + wedge family, seed 1). Control for H1: G0c (same rule, no wedge family, seed 1) on the 45 fixture contexts. Wave 2: Gvw (Phase 2.14 state-value transfer from the wave-1 graphs + wedge family, seed 2). World model: Phase 2.8 architecture (`train28`), 6,000 steps from scratch on the GPU, no warm start; V: Phase 2.10b recipe on the same play; graph cache: wave-1 graphs. Outcome model: Phase 2.8c `pom/p`, reused and declared. Evaluation: the 1,080-trial official matrix (20 tools × 36 objects, fixture / no fixture, five goal strata), 600 actions, same validity rules as Phase 2.10b.

## Experiment 0 — smoke test of the primitive (one scene each, before the design was frozen)
| smoke scene (seed 97, 12 decisions, 1 scene) | arm | labelled branches | wedge branches | wedge tip onsets (≥ 25°) | settled face changes from flat by a wedge branch | peak tilt of wedge branches mean / max |
|---|---|---|---|---|---|---|
| pudding box, banana, low step | Uw | 84 | 11 | 7 | 1 | 40° / 92° |
| foam brick, sugar box, straight wall | Uw | 90 | 16 | 0 | 0 | 2° / 4° |
| Wrigley box, large marker, turned wall | Uw | 93 | 0 | — | — | — |

Reading: on a low step the family does what was asked (the step blocks the bottom edge, the push above the centre of mass turns the object to standing, deeper push = more rotation); against a wall of the object's own height there is no edge to pivot over, so pressing cannot tip it — walls remain the domain of the existing brace / pivot families; the turned-wall arc stage found no candidate under the strict contact filter (loosened afterwards to −0.3 on the face-normal test).

## Experiment 1 — the wedge family in goal-free play (H1; paired G0cw − G0c on the same scenes)
| arm | sessions (partial) | charged ticks | branches | distinct nodes (mean) | transitions (mean) | node-curve AUC | tool-induced settled face changes (sessions ≥ 1) | with fixture contact | flat → standing/edge | wedge branches | wedge: tip onsets / face changes / flat → standing |
|---|---|---|---|---|---|---|---|---|---|---|---|
| G0c · local continuation rule without the wedge family (control) | 45 (0) | 720,000 | 14,539 | 30.44 | 29.07 | 16.098 | 1096 (42/45) | 561 | 86 | 0 | 0 / 0 / 0 |
| G0cw · local continuation rule + wedge family (ours, wave 1) | 60 (0) | 960,000 | 19,423 | 24.82 | 29.38 | 12.67 | 1672 (56/60) | 1105 | 119 | 5922 | 1257 / 707 / 38 |

| contrast (paired by context, cluster bootstrap, 95 %) | n | Δ distinct nodes | Δ transitions | Δ node AUC | Δ face changes | wins/ties/losses | Δ fixture-assisted | Δ flat → standing | Δ tip onsets |
|---|---|---|---|---|---|---|---|---|---|
| G0cw-G0c | 45 | +1.36 [-1.27, +4.00] (n = 45) | +4.11 [+0.42, +8.09] (n = 45) | +0.02 [-1.04, +1.08] (n = 45) | +7.00 [-0.22, +13.96] (n = 45) | 25/3/17 | +12.09 [+5.38, +18.58] (n = 45) | +0.02 [-0.73, +0.73] (n = 45) | +9.64 [+0.29, +18.56] (n = 45) |

### By fixture family
| fixture family | n pairs | face changes: ours / control | Δ face changes | flat → standing: ours / control | Δ flat → standing | Δ distinct nodes | wedge branches (ours) | wedge onsets / face changes |
|---|---|---|---|---|---|---|---|---|
| no fixture | 0 | — | — | — | — | — | — | — |
| straight wall (i) | 15 | 216 / 311 | -6.33 [-20.34, +4.80] (n = 15) | 1 / 8 | -0.47 [-1.13, +0.00] (n = 15) | -4.33 [-9.00, +0.14] (n = 15) | 1967 | 147 / 73 |
| low step (ii) | 15 | 746 / 487 | +17.27 [+5.67, +28.07] (n = 15) | 71 / 67 | +0.27 [-1.73, +2.00] (n = 15) | +5.07 [+0.80, +10.07] (n = 15) | 2013 | 696 / 377 |
| turned wall (iii) | 15 | 449 / 298 | +10.07 [+1.53, +19.53] (n = 15) | 15 / 11 | +0.27 [-0.73, +1.40] (n = 15) | +3.33 [+0.20, +6.33] (n = 15) | 1942 | 414 / 257 |

### Scene starts without a feasible proposal
Scene starts are identical for the two arms (same context seed → same fixture layout, object pose and tool); a scene ends at once when no proposal of the pool passes the feasibility filters (reach, collision, contact). Without the wedge family about a fifth of the fixture-context scenes end this way; with it almost none do — the family supplies feasible contacts (on the face away from the fixture) in starts where the other families find none. The charged-tick budget is the same, so the control spends it on more, shorter scenes.

| fixture family | arm | contexts | scenes | abandoned at the first decision (empty pool) | decisions | mean charged ticks per scene |
|---|---|---|---|---|---|---|
| no fixture | G0cw | 15 | 74 | 0 (0 %) | 839 | 3243 |
| straight wall (i) | G0cw | 15 | 65 | 3 (5 %) | 682 | 3692 |
| straight wall (i) | G0c | 15 | 111 | 22 (20 %) | 733 | 2162 |
| low step (ii) | G0cw | 15 | 69 | 1 (1 %) | 723 | 3478 |
| low step (ii) | G0c | 15 | 106 | 17 (16 %) | 747 | 2264 |
| turned wall (iii) | G0cw | 15 | 68 | 3 (4 %) | 655 | 3529 |
| turned wall (iii) | G0c | 15 | 148 | 30 (20 %) | 742 | 1622 |


## Experiment 2 — models trained from scratch on the 2.15 play
Each world model is scored on its own validation split (different data), so this table shows that the from-scratch model trains to the same error range as the previous models, not which is better; the matched comparison is the held-out table below. V is scored on the same four held-out objects under both recipes.

| world model | own validation split: rotation error mean / median / p90 at 1 step (deg) | at 5 steps | at 15 steps | position error mean at 1 / 5 / 15 steps (cm) |
|---|---|---|---|---|
| w215 (from scratch, 2.15 play, 6,000 steps) | 1.13 / 0.41 / 2.69 | 3.13 / 1.40 / 7.70 | 7.05 / 3.00 / 18.35 | 0.12 / 0.37 / 0.91 |
| c10b (Phase 2.10b, previous controller's model) | 1.05 / 0.31 / 2.72 | 2.95 / 1.12 / 7.09 | 6.19 / 2.45 / 15.04 | 0.11 / 0.33 / 0.76 |
| c5w (Phase 2.10, family of the best previous models) | 1.04 / 0.24 / 2.59 | 3.04 / 1.22 / 7.57 | 6.29 / 2.50 / 14.81 | 0.10 / 0.33 / 0.78 |

| reachability model V | training samples | held-out samples (objects) | AUC h1 / h2 / h4 | Brier h1 / h2 / h4 | ECE h1 |
|---|---|---|---|---|---|
| v215 (2.15 play) | 37,250 | 3,588 (pudding box, fish toothbrush holder, wood block, plant container) | 0.960 / 0.953 / 0.954 | 0.075 / 0.087 / 0.087 | 0.010 |
| v1 (Phase 2.10b) | 82,223 | 18,742 (pudding box, fish toothbrush holder, wood block, plant container) | 0.948 / 0.943 / 0.944 | 0.088 / 0.095 / 0.095 | 0.005 |

### Held-out world-model error (free-running, by what really happened)
Held-out set: uniform play of the nine Phase 2.14 unseen-category contexts (seed 1; never used for training by any model), 499 rollouts; combined error = rotation / 30° + position / 3 cm (the task tolerances); 'no motion' = predicting that the object stays. c5w is the world model behind the previous best controller's family (the controller itself uses c10b, a 2.10b fine-tune of it); w215 is trained from scratch on the 2.15 play only (6,000 steps) and w215c is the same run continued for 6,000 more steps (the model of the main controller after the switch of DECISIONS 8). G0c214 (Phase 2.14's fine-tune) is in `wm_err/ood.json`.

| class (n rollouts @30) | no motion: combined error @10 / @30 / @60 | c5w: combined error @10 / @30 / @60 | w215: combined error @10 / @30 / @60 | w215c: combined error @10 / @30 / @60 |
|---|---|---|---|---|
| tipped (25) | 2.718 / 6.945 / nan | 1.295 / 2.818 / nan | 1.629 / 4.279 / nan | 1.511 / 3.312 / nan |
| fell back (15) | 1.070 / 1.675 / nan | 0.908 / 1.311 / nan | 0.794 / 1.380 / nan | 0.835 / 1.418 / nan |
| slid (160) | 1.300 / 2.423 / 2.446 | 0.433 / 1.016 / 1.616 | 0.494 / 1.071 / 1.708 | 0.458 / 0.998 / 1.598 |
| stayed (95) | 0.360 / 0.390 / 0.374 | 0.237 / 0.533 / 0.891 | 0.285 / 0.615 / 1.011 | 0.253 / 0.588 / 0.906 |
| fixture contact (31) | 1.174 / 2.430 / 1.752 | 0.424 / 1.022 / 1.034 | 0.601 / 1.552 / 2.065 | 0.570 / 1.401 / 1.793 |
| all (295) | 1.107 / 2.113 / 1.518 | 0.454 / 1.028 / 1.377 | 0.524 / 1.211 / 1.481 | 0.486 / 1.083 / 1.352 |


## Experiment 3 — closed-loop success on the Phase 2.10b official benchmark (H2)
| controller | valid trials | all | reorientation yaw | reorientation face | reposition | repose yaw | repose face | with fixture | without |
|---|---|---|---|---|---|---|---|---|---|
| c10b_m0 · frozen Phase 2.10b controller (previous models) | 955 | 566/955 (59.3 %) | 156/175 (89.1 %) | 48/177 (27.1 %) | 261/300 (87.0 %) | 93/153 (60.8 %) | 8/150 (5.3 %) | 374/640 (58.4 %) | 192/315 (61.0 %) |
| ours210 · frozen Phase 2.10 controller (2.10b protocol) | 955 | 571/955 (59.8 %) | 166/177 (93.8 %) | 50/177 (28.2 %) | 262/298 (87.9 %) | 85/153 (55.6 %) | 8/150 (5.3 %) | 379/641 (59.1 %) | 192/314 (61.2 %) |
| r1_m3h · previous models + value pre-rank + hold (best previous, 64.9 %) | 957 | 621/957 (64.9 %) | 160/176 (90.9 %) | 54/176 (30.7 %) | 287/300 (95.7 %) | 106/152 (69.7 %) | 14/153 (9.2 %) | 415/640 (64.8 %) | 206/317 (65.0 %) |
| ours215c · from-scratch world model (w215c) + V + wedge family + graph cache (this phase, main) | 707 | 466/707 (65.9 %) | 119/131 (90.8 %) | 33/129 (25.6 %) | 216/225 (96.0 %) | 85/112 (75.9 %) | 13/110 (11.8 %) | 312/471 (66.2 %) | 154/236 (65.2 %) |
| ablation · ours215c without the wedge family (face strata, partial: stopped at 12:15 for the diagnostic below) | 82 | 18/82 (21.9 %) | — | 13/43 (30.2 %) | — | — | 5/39 (12.8 %) | 9/54 (16.7 %) | 9/28 (32.1 %) |
| ablation · previous models + wedge family only | 140 | 24/140 (17.1 %) | — | 18/77 (23.4 %) | — | — | 6/63 (9.5 %) | 15/87 (17.2 %) | 9/53 (17.0 %) |
| diagnostic (post hoc) · ours215c with a wedge-dominated pool for support-face goals (80 %), no graph cache | 59 | 17/59 (28.8 %) | — | 14/32 (43.8 %) | — | — | 3/27 (11.1 %) | 9/31 (29.0 %) | 8/28 (28.6 %) |
| Phase 2.15b A1 · ours215c with the outcome model retrained from scratch on the 2.15 play | 46 | 13/46 (28.3 %) | — | 9/28 (32.1 %) | — | — | 4/18 (22.2 %) | 13/46 (28.3 %) | — |
| Phase 2.15b A1 · ours215c scored by the world model alone | 21 | 4/21 (19.1 %) | — | 3/15 (20.0 %) | — | — | 1/6 (16.7 %) | 4/21 (19.1 %) | — |
| archived · ours215 with the first world model w215 (252 trials before the switch of DECISIONS 8; not pooled) | 225 | 159/225 (70.7 %) | 40/45 (88.9 %) | 12/42 (28.6 %) | 71/72 (98.6 %) | 31/34 (91.2 %) | 5/32 (15.6 %) | 100/141 (70.9 %) | 59/84 (70.2 %) |
| archived · no-wedge ablation with w215 (38 trials, not pooled) | 38 | 9/38 (23.7 %) | — | 8/25 (32.0 %) | — | — | 1/13 (7.7 %) | 3/10 (30.0 %) | 6/28 (21.4 %) |
| ablation · ours215 without the graph cache | 6 | 2/6 (33.3 %) | — | 2/6 (33.3 %) | — | — | — | — | 2/6 (33.3 %) |

**Paired contrasts** (a trial counts when both controllers ran it validly; the previous controllers' records are the Phase 2.10b / 2.14 ones on the same manifest):

| contrast (same trials, valid for both) | n | Δ success (pp, cluster bootstrap by context) | discordant (A only / B only) | McNemar p | rates A / B | face strata Δ (n) | face strata with a fixture Δ (n) | repose Δ (n) | with fixture Δ (n) | without fixture Δ (n) |
|---|---|---|---|---|---|---|---|---|---|---|
| ours215c-r1_m3h | 692 | +0.6 pp [-1.8, +3.0] | 52 / 48 | 0.7644 | 66.0 / 65.5 | +0.0 (234) | -2.6 (154) | +0.9 (218) | +0.0 (461) | +1.7 (231) |
| ours215c-ours210 | 691 | +5.2 pp [+2.6, +8.1] | 76 / 40 | 0.0011 | 65.8 / 60.6 | +1.7 (234) | +1.9 (154) | +11.5 (218) | +6.3 (462) | +3.1 (229) |
| ours215c-c10b_m0 | 691 | +6.4 pp [+4.1, +9.1] | 85 / 41 | 0.0001 | 65.7 / 59.3 | +2.6 (234) | +4.5 (154) | +10.1 (219) | +7.6 (462) | +3.9 (229) |
| ours215c-ours215c_nowedge | 82 | +1.2 pp [+0.0, +3.9] | 4 / 3 | 1.0 | 23.2 / 21.9 | +1.2 (82) | +1.9 (54) | +0.0 (39) | +1.9 (54) | +0.0 (28) |
| r1_wedge-r1_m3h | 138 | -2.9 pp [-5.1, -0.7] | 5 / 9 | 0.424 | 17.4 / 20.3 | -2.9 (138) | -4.7 (85) | -1.6 (62) | -4.7 (85) | +0.0 (53) |
| ours215c_nowedge-r1_m3h | 80 | -2.5 pp [-11.5, +11.1] | 6 / 8 | 0.7905 | 21.2 / 23.8 | -2.5 (80) | -9.4 (53) | +0.0 (38) | -9.4 (53) | +11.1 (27) |
| ours215c-r1_wedge | 136 | +2.9 pp [-2.8, +7.6] | 13 / 9 | 0.5235 | 19.9 / 16.9 | +2.9 (136) | -1.2 (84) | +1.6 (62) | -1.2 (84) | +9.6 (52) |
| ours215c_wedgeforce-ours215c | 58 | +1.7 pp [-3.6, +7.4] | 5 / 4 | 1.0 | 29.3 / 27.6 | +1.7 (58) | +6.7 (30) | -3.9 (26) | +6.7 (30) | -3.6 (28) |
| ours215c_wedgeforce-r1_m3h | 57 | +5.3 pp [+0.0, +33.3] | 5 / 2 | 0.4531 | 28.1 / 22.8 | +5.3 (57) | +3.3 (30) | +0.0 (26) | +3.3 (30) | +7.4 (27) |
| ours215c_pom215-ours215c | 45 | +8.9 pp [+0.0, +13.8] | 6 / 2 | 0.2891 | 28.9 / 20.0 | +8.9 (45) | +8.9 (45) | +11.8 (17) | +8.9 (45) | — |
| ours215c_pom215-r1_m3h | 45 | +2.2 pp [-6.2, +6.9] | 6 / 5 | 1.0 | 26.7 / 24.4 | +2.2 (45) | +2.2 (45) | +5.6 (18) | +2.2 (45) | — |
| ours215c_wmonly-ours215c | 21 | +0.0 pp [+0.0, +0.0] | 2 / 2 | 1.0 | 19.1 / 19.1 | +0.0 (21) | +0.0 (21) | +0.0 (6) | +0.0 (21) | — |
| ours215_w215a-r1_m3h | 221 | +2.3 pp [+0.0, +6.0] | 19 / 14 | 0.4869 | 71.0 / 68.8 | -1.4 (71) | -2.3 (44) | +9.4 (64) | +0.0 (138) | +6.0 (83) |

### Proposal funnel on the support-face strata (why the primitive does or does not act in MPC)
The planner draws 30 % of its proposals from the wedge family when the goal needs a support-face change and a fixture is within 25 cm (120 of the 360 face-strata trials have no fixture, so the family cannot act there); whether one is executed depends on the ranking (V pre-rank, then outcome-model / world-model scoring). Proposed counts are summed over all decisions of the trial; executed counts are the proposals actually run.

| controller (face strata, valid trials so far) | trials | decisions | executed by family (top 6) | wedge proposed → executed (push / arc) | successful trials | executed families in successful trials |
|---|---|---|---|---|---|---|
| ours215c · from-scratch world model (w215c) + V + wedge family + graph cache (this phase, main) | 240 | 3,427 | arc 1610, geo 1008, graph 259, retry 227, push 116, wedge_push 85 | 53,019 / 1,831 → 85 / 4 | 46 | arc 153, geo 42, push 17, graph 14, rise 13 |
| ablation · ours215c without the wedge family (face strata, partial: stopped at 12:15 for the diagnostic below) | 82 | 1,181 | arc 509, geo 421, retry 81, graph 79, push 51, rise 21 | 0 / 0 → 0 / 0 | 18 | arc 87, geo 22, retry 11, push 5, rise 3 |
| ablation · previous models + wedge family only | 140 | 1,925 | arc 902, geo 683, retry 154, push 61, wedge_push 59, mem 33 | 31,714 / 1,578 → 59 / 4 | 24 | arc 87, geo 16, push 10, retry 9, wedge_push 5 |
| diagnostic (post hoc) · ours215c with a wedge-dominated pool for support-face goals (80 %), no graph cache | 60 | 775 | arc 382, geo 261, retry 52, wedge_push 25, push 23, rise 19 | 30,194 / 1,113 → 25 / 0 | 18 | arc 60, geo 17, rise 10, retry 5, wedge_push 5 |


## Failures and limitations
See `FAILURES_215.md`. The wedge family needs a step-like edge: walls of the object's height block but do not tip it. The outcome model is the Phase 2.8c one (not retrained). One seed per wave; the H1 control covers the 45 fixture contexts of wave 1 only.

## Reproduction
`HANDOFF_215.md` lists one resume command per stage; every session, trial and model is rebuilt from files on disk. Records: `results/phase_2_15/play/<arm>/s<seed>/<ctx>/` (index, graph, rec, trace, dlog, ticks, states), `wm/w215`, `value/`, `mpc/<ctrl>/official_t600/<trial>.json`, `videos/`.
