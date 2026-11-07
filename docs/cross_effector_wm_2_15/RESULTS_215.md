# Phase 2.15 results — environment-constraint tipping primitive and a from-scratch pipeline on the Phase 2.10b official benchmark

Updated 2026-11-07 09:06 CET. **Status: PARTIAL — play done (H1 measured), models trained, benchmark running (63/1,080 trials recorded).** Built by `scripts/v215/page215.py` from `results/phase_2_15/summary_play.json`, `wm_err/ood.json`, `bench.json` (commit 53bc8fa, design sha 5d587999c814). Plan: `PLAN_215.md`; decisions: `DECISIONS_215.md`; failures: `FAILURES_215.md`; handoff: `HANDOFF_215.md`. Benchmark progress: ours215: 63/1080 trials recorded; ours215_nowedge: 7/1080 trials recorded; ours215_nograph: 6/1080 trials recorded.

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
Held-out set: uniform play of the nine Phase 2.14 unseen-category contexts (seed 1; never used for training by any model), 499 rollouts; combined error = rotation / 30° + position / 3 cm (the task tolerances); 'no motion' = predicting that the object stays. c5w is the world model behind the previous best controller; w215 is trained from scratch on the 2.15 play only.

| class (n rollouts @30) | no motion: combined error @10 / @30 / @60 | c5w: combined error @10 / @30 / @60 | G0c214: combined error @10 / @30 / @60 | w215: combined error @10 / @30 / @60 |
|---|---|---|---|---|
| tipped (25) | 2.718 / 6.945 / nan | 1.295 / 2.818 / nan | 1.347 / 2.903 / nan | 1.629 / 4.279 / nan |
| fell back (15) | 1.070 / 1.675 / nan | 0.908 / 1.311 / nan | 0.878 / 1.305 / nan | 0.794 / 1.380 / nan |
| slid (160) | 1.300 / 2.423 / 2.446 | 0.433 / 1.016 / 1.616 | 0.428 / 0.967 / 1.550 | 0.494 / 1.071 / 1.708 |
| stayed (95) | 0.360 / 0.390 / 0.374 | 0.237 / 0.533 / 0.891 | 0.230 / 0.477 / 0.801 | 0.285 / 0.615 / 1.011 |
| fixture contact (31) | 1.174 / 2.430 / 1.752 | 0.424 / 1.022 / 1.034 | 0.436 / 0.987 / 0.963 | 0.601 / 1.552 / 2.065 |
| all (295) | 1.107 / 2.113 / 1.518 | 0.454 / 1.028 / 1.377 | 0.451 / 0.990 / 1.279 | 0.524 / 1.211 / 1.481 |


## Experiment 3 — closed-loop success on the Phase 2.10b official benchmark (H2)
_Not available yet._


## Failures and limitations
See `FAILURES_215.md`. The wedge family needs a step-like edge: walls of the object's height block but do not tip it. The outcome model is the Phase 2.8c one (not retrained). One seed per wave; the H1 control covers the 45 fixture contexts of wave 1 only.

## Reproduction
`HANDOFF_215.md` lists one resume command per stage; every session, trial and model is rebuilt from files on disk. Records: `results/phase_2_15/play/<arm>/s<seed>/<ctx>/` (index, graph, rec, trace, dlog, ticks, states), `wm/w215`, `value/`, `mpc/<ctrl>/official_t600/<trial>.json`, `videos/`.
