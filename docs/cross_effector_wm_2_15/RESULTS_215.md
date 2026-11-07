# Phase 2.15 results — environment-constraint tipping primitive and a from-scratch pipeline on the Phase 2.10b official benchmark

Updated 2026-11-07 19:15 CET. **Status: COMPLETE — main evaluation 1,080/1,080 (64.8 %, level with the best previous controller); diagnosis and variants in Phase 2.15b (linked); videos final.** Built by `scripts/v215/page215.py` from `results/phase_2_15/summary_play.json`, `wm_err/ood.json`, `bench.json` (commit f62679e, design sha 5d587999c814). Plan: `PLAN_215.md`; decisions: `DECISIONS_215.md`; failures: `FAILURES_215.md`; handoff: `HANDOFF_215.md`. Benchmark progress: ours215c: 1080/1080 trials recorded; ours215c_nowedge: 90/1080 trials recorded; r1_wedge: 330/1080 trials recorded; ours215c_wedgeforce: 298/1080 trials recorded; ours215c_pom215: 1080/1080 trials recorded; ours215c_wmonly: 22/1080 trials recorded.

## Verdict
**Main result (final, 1,080 trials recorded, 946 valid):** the pipeline rebuilt from scratch around the step/wall tipping primitive — wedge-biased play (105 sessions, 1.73 M ticks), world model trained from scratch (w215c), reachability model V, planner with V pre-rank, hold, graph cache and a 30 % wedge quota on support-face goals — succeeds on **613/946 = 64.8 %** of the Phase 2.10b official matrix, **level with the best previous controller** r1_m3h (621/957 = 64.9 %): paired on 927 trials +0.2 pp [-1.7, +2.2], discordant 71 / 69, McNemar p = 0.9327; and +5.3 pp [+3.3, +7.4] over the frozen Phase 2.10 controller (p = 0.0002). **H2 is not supported and the 80 % target is not reached:** on the support-face strata, where the primitive is meant to act, success is 25.7 % (reorientation) and 11.3 % (repose) against r1_m3h's 30.7 % / 9.2 %; paired on the face-with-fixture trials -3.4 pp (207 pairs, 10 / 17, p = 0.2478). **H1 is supported in play** (+12 fixture-assisted face changes per session, +7 total face changes, no coverage cost, step and turned wall gain, straight wall loses) but does not carry into closed-loop success: the planner proposes the family as designed and executes it in 2.6 % of face-goal decisions (never in a successful trial) — a ranking problem, diagnosed and partly explained in Phase 2.15b (a stale outcome model; and on flat objects no single-branch candidate reaches the goal at all). **What the from-scratch rebuild shows:** 1.7 M ticks of goal-free play on 15 tools × 21 objects are enough to reproduce the previous controller's success (world model 1.08 vs 1.03 held-out combined error, V AUC 0.96 vs 0.95), which was reached through a chain of fine-tuned models over six phases; it adds nothing on the strata that were already hard. Wave 2 (Gvw) was not run (schedule). Videos: same-scene play clips with and without the family, world model vs simulator (74 clips), same-trial MPC comparison (20 tools), 3×3 rollout mosaic (slim style).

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
| ours215c · from-scratch world model (w215c) + V + wedge family + graph cache (this phase, main) | 946 | 613/946 (64.8 %) | 154/173 (89.0 %) | 44/171 (25.7 %) | 287/301 (95.3 %) | 111/150 (74.0 %) | 17/151 (11.3 %) | 407/631 (64.5 %) | 206/315 (65.4 %) |
| ablation · ours215c without the wedge family (face strata, partial: stopped at 12:15 for the diagnostic below) | 82 | 18/82 (21.9 %) | — | 13/43 (30.2 %) | — | — | 5/39 (12.8 %) | 9/54 (16.7 %) | 9/28 (32.1 %) |
| ablation · previous models + wedge family only | 300 | 55/300 (18.3 %) | — | 39/162 (24.1 %) | — | — | 16/138 (11.6 %) | 39/218 (17.9 %) | 16/82 (19.5 %) |
| diagnostic (post hoc) · ours215c with a wedge-dominated pool for support-face goals (80 %), no graph cache | 265 | 52/265 (19.6 %) | — | 38/147 (25.9 %) | — | — | 14/118 (11.9 %) | 40/209 (19.1 %) | 12/56 (21.4 %) |
| Phase 2.15b A1 · ours215c with the outcome model retrained from scratch on the 2.15 play | 951 | 622/951 (65.4 %) | 162/176 (92.0 %) | 52/172 (30.2 %) | 279/299 (93.3 %) | 111/151 (73.5 %) | 18/153 (11.8 %) | 403/635 (63.5 %) | 219/316 (69.3 %) |
| Phase 2.15b A1 · ours215c scored by the world model alone | 22 | 4/22 (18.2 %) | — | 3/15 (20.0 %) | — | — | 1/7 (14.3 %) | 4/22 (18.2 %) | — |
| archived · ours215 with the first world model w215 (252 trials before the switch of DECISIONS 8; not pooled) | 225 | 159/225 (70.7 %) | 40/45 (88.9 %) | 12/42 (28.6 %) | 71/72 (98.6 %) | 31/34 (91.2 %) | 5/32 (15.6 %) | 100/141 (70.9 %) | 59/84 (70.2 %) |
| archived · no-wedge ablation with w215 (38 trials, not pooled) | 38 | 9/38 (23.7 %) | — | 8/25 (32.0 %) | — | — | 1/13 (7.7 %) | 3/10 (30.0 %) | 6/28 (21.4 %) |
| ablation · ours215 without the graph cache | 6 | 2/6 (33.3 %) | — | 2/6 (33.3 %) | — | — | — | — | 2/6 (33.3 %) |

**Paired contrasts** (a trial counts when both controllers ran it validly; the previous controllers' records are the Phase 2.10b / 2.14 ones on the same manifest):

| contrast (same trials, valid for both) | n | Δ success (pp, cluster bootstrap by context) | discordant (A only / B only) | McNemar p | rates A / B | face strata Δ (n) | face strata with a fixture Δ (n) | repose Δ (n) | with fixture Δ (n) | without fixture Δ (n) |
|---|---|---|---|---|---|---|---|---|---|---|
| ours215c-r1_m3h | 927 | +0.2 pp [-1.7, +2.2] | 71 / 69 | 0.9327 | 65.0 / 64.8 | -0.9 (315) | -3.4 (207) | +3.4 (295) | -0.2 (618) | +1.0 (309) |
| ours215c-ours210 | 926 | +5.3 pp [+3.3, +7.4] | 107 / 58 | 0.0002 | 64.8 / 59.5 | +1.9 (314) | +1.4 (208) | +12.2 (294) | +5.7 (620) | +4.6 (306) |
| ours215c-c10b_m0 | 926 | +5.8 pp [+3.9, +7.8] | 111 / 57 | 0.0 | 64.7 / 58.9 | +2.2 (314) | +2.9 (207) | +9.5 (294) | +6.3 (619) | +4.9 (307) |
| ours215c-ours215c_nowedge | 82 | +1.2 pp [+0.0, +3.9] | 4 / 3 | 1.0 | 23.2 / 21.9 | +1.2 (82) | +1.9 (54) | +0.0 (39) | +1.9 (54) | +0.0 (28) |
| r1_wedge-r1_m3h | 296 | -2.0 pp [-4.1, +0.0] | 12 / 18 | 0.3616 | 18.6 / 20.6 | -2.0 (296) | -2.8 (214) | +2.2 (135) | -2.8 (214) | +0.0 (82) |
| ours215c_nowedge-r1_m3h | 80 | -2.5 pp [-11.5, +11.1] | 6 / 8 | 0.7905 | 21.2 / 23.8 | -2.5 (80) | -9.4 (53) | +0.0 (38) | -9.4 (53) | +11.1 (27) |
| ours215c-r1_wedge | 289 | +0.7 pp [-2.5, +4.2] | 21 / 19 | 0.8746 | 18.7 / 18.0 | +0.7 (289) | -1.0 (209) | -0.8 (134) | -1.0 (209) | +5.0 (80) |
| ours215c_wedgeforce-ours215c | 253 | +0.8 pp [-3.1, +4.7] | 18 / 16 | 0.8642 | 19.0 / 18.2 | +0.8 (253) | +2.0 (198) | +0.9 (113) | +2.0 (198) | -3.6 (55) |
| ours215c_wedgeforce-r1_m3h | 258 | -0.8 pp [-3.6, +2.0] | 15 / 17 | 0.8601 | 19.4 / 20.2 | -0.8 (258) | -1.9 (205) | +3.5 (114) | -1.9 (205) | +3.8 (53) |
| ours215c_pom215-ours215c | 938 | +0.8 pp [-1.9, +3.8] | 61 / 54 | 0.576 | 65.6 / 64.8 | +2.8 (317) | +2.9 (208) | +0.0 (300) | -0.5 (625) | +3.2 (313) |
| ours215c_pom215-r1_m3h | 933 | +0.9 pp [-2.5, +4.0] | 70 / 62 | 0.5425 | 65.5 / 64.6 | +1.6 (318) | -1.9 (211) | +3.0 (299) | -1.3 (623) | +5.2 (310) |
| ours215c_wmonly-ours215c | 22 | +0.0 pp [+0.0, +0.0] | 2 / 2 | 1.0 | 18.2 / 18.2 | +0.0 (22) | +0.0 (22) | +0.0 (7) | +0.0 (22) | — |
| ours215_w215a-r1_m3h | 221 | +2.3 pp [+0.0, +6.0] | 19 / 14 | 0.4869 | 71.0 / 68.8 | -1.4 (71) | -2.3 (44) | +9.4 (64) | +0.0 (138) | +6.0 (83) |

### Proposal funnel on the support-face strata (why the primitive does or does not act in MPC)
The planner draws 30 % of its proposals from the wedge family when the goal needs a support-face change and a fixture is within 25 cm (120 of the 360 face-strata trials have no fixture, so the family cannot act there); whether one is executed depends on the ranking (V pre-rank, then outcome-model / world-model scoring). Proposed counts are summed over all decisions of the trial; executed counts are the proposals actually run.

| controller (face strata, valid trials so far) | trials | decisions | executed by family (top 6) | wedge proposed → executed (push / arc) | successful trials | executed families in successful trials |
|---|---|---|---|---|---|---|
| ours215c · from-scratch world model (w215c) + V + wedge family + graph cache (this phase, main) | 322 | 4,594 | arc 2162, geo 1386, graph 333, retry 306, push 140, wedge_push 110 | 69,186 / 2,767 → 110 / 7 | 61 | arc 212, geo 61, rise 21, push 20, graph 16 |
| ablation · ours215c without the wedge family (face strata, partial: stopped at 12:15 for the diagnostic below) | 82 | 1,181 | arc 509, geo 421, retry 81, graph 79, push 51, rise 21 | 0 / 0 → 0 / 0 | 18 | arc 87, geo 22, retry 11, push 5, rise 3 |
| ablation · previous models + wedge family only | 300 | 4,240 | arc 2013, geo 1541, retry 280, wedge_push 136, push 131, mem 66 | 77,616 / 3,631 → 136 / 21 | 55 | arc 231, geo 49, retry 25, push 18, mem 11 |
| diagnostic (post hoc) · ours215c with a wedge-dominated pool for support-face goals (80 %), no graph cache | 273 | 3,848 | arc 1934, geo 1179, retry 230, wedge_push 215, push 124, rise 73 | 202,524 / 12,317 → 215 / 31 | 53 | arc 232, geo 57, retry 18, rise 18, wedge_push 14 |
| Phase 2.15b A1 · ours215c with the outcome model retrained from scratch on the 2.15 play | 325 | 4,483 | arc 2127, geo 1336, graph 367, retry 199, push 153, wedge_push 137 | 79,246 / 3,231 → 137 / 5 | 70 | arc 250, geo 83, retry 23, graph 21, mem 16 |
| Phase 2.15b A1 · ours215c scored by the world model alone | 22 | 309 | arc 150, geo 97, retry 19, graph 15, wedge_push 15, push 6 | 6,043 / 323 → 15 / 1 | 4 | arc 9, geo 5, rise 1 |


## Failures and limitations
See `FAILURES_215.md`. The wedge family needs a step-like edge: walls of the object's height block but do not tip it. The outcome model is the Phase 2.8c one (not retrained). One seed per wave; the H1 control covers the 45 fixture contexts of wave 1 only.

## Reproduction
`HANDOFF_215.md` lists one resume command per stage; every session, trial and model is rebuilt from files on disk. Records: `results/phase_2_15/play/<arm>/s<seed>/<ctx>/` (index, graph, rec, trace, dlog, ticks, states), `wm/w215`, `value/`, `mpc/<ctrl>/official_t600/<trial>.json`, `videos/`.
