# Phase 2.15b plan — why more diverse play does not raise closed-loop success, tool-geometry-specific primitives, and 3×3 rollout mosaics

Written 2026-11-07 12:18 CET (user direction 12:10 CET, 2026-11-07; the user is away for the afternoon; autonomous research with an extended budget — planned until ≈ 22:00 CET, wrap-up earlier if the decisive experiments finish). Parent: Phase 2.15 (`docs/cross_effector_wm_2_15/`), whose main evaluation is still running and is closed first (page, verdict, 3×3 mosaics).

## User directions (verbatim gist)
1. Different tools can have their own manipulation primitives — a spoon or a fork can **scoop** the object against the fixture. The agent should indicate such category-specific primitives so that more diverse primitives are discovered.
2. The improved play behaviour diversity (Phase 2.15 H1: +12 fixture-assisted face changes per session) **does not translate into MPC success** (interim: ours215c level with r1_m3h; face-with-fixture stratum even −5.6 pp on 90 pairs). This must be checked, thought through deeply and improved.
3. Both subphases must output **3×3 overall videos** of MPC rollouts, in-domain and OOD, like previous phases, with fewer words (only category name, id / OOD, status), slimmer force annotation.

## Part A — the play → MPC gap (decisive diagnosis first, then one fix at a time)
**Observation (2.15 funnel, face strata, 147 trials, 2,140 decisions):** the planner proposes ≈ 14 wedge candidates per decision when the goal needs a face change, executes 55 (2.6 % of decisions) and none in a successful trial. So the primitive is proposed but not chosen. Candidate causes, each with a test:
- **A1 Ranking by a stale outcome model.** The planner scores candidates with the Phase 2.8c primitive outcome model (`pom/p`, never trained on wedge contacts) mixed with the world model (w_wm 0.75). A model that has never seen a family predicts "no motion" for it → the family never ranks first. *Test:* retrain the outcome model from scratch on the 2.15 play (`pom215`, same roots as the world model; GPU, launched 12:20) and evaluate `ours215c_pom215` on the face-with-fixture stratum (240 trials) paired against ours215c; secondary: WM-only scoring (w_wm 1.0).
- **A2 World model under-predicts wedge-induced tipping.** w215c's held-out error on tipped rollouts is 3.3 vs 2.8 (c5w). *Test:* frozen-candidate-set audit — on 24 face-with-fixture decisions (logged states), score every candidate by (i) the planner's own ranking, (ii) the world model alone, (iii) a **privileged simulator oracle** (roll each candidate out in the simulator from the saved state; labelled unmistakably as an upper-bound diagnostic). Report the rank of the best oracle candidate under each predictor and how often a wedge candidate is the oracle's best. This separates proposal coverage / dynamics prediction / ranking.
- **A3 The primitive does not deliver in the benchmark's geometry even when executed.** *Test:* `ours215c_wedgeforce` (running: wedge-dominated pool on face goals). If its face-with-fixture success is not above ours215c's, executed wedges do not help here; then compare the benchmark's object–fixture start gaps with the play's (the play starts objects within 25 cm of a fixture by design; the benchmark places fixtures by the 2.10b recipe).
- **A4 Graph-cache replacement crowds the pool.** 12,652 of 12,654 graph retrievals replaced proposals. *Test:* already measured null in 2.14; a no-graph variant only if A1–A3 leave the gap unexplained.
Decision rule (written now): a variant is kept only if its paired face-with-fixture success exceeds ours215c's with the bootstrap interval excluding 0 on ≥ 150 pairs; otherwise reported as null.

## Part B — tool-geometry-specific primitives ("scoop" family)
Rule of the repository: general method code may not branch on tool or object names; the agent *indicates* candidate primitives from **tool geometry**, and category names appear only in reports. Family **scoop** (proposed): a tool with a thin, elongated end (end thickness ≤ 1.5 cm and length ≥ 6 cm by the tool's own descriptor, which spoons, forks, screwdrivers, the marker and the wrench satisfy; cans, balls, cups and the sponge do not) slides its end **under the object's bottom edge** while the object is against a fixture (the fixture stops the object from sliding away), then **lifts and rotates** about the fixture edge — a lever with the fixture as fulcrum. Expressed as a two-leg contact screw in the generic parameterisation (leg 1: horizontal insertion along the table at the bottom edge on the far side; leg 2: an arc about the fixture-edge axis), so play, planner and graph cache handle it like any other contact. Steps: implement (`play/scoop215b.py`), smoke on 3 scenes (spoon / fork / marker × step / wall), play comparison on the 2.15 contexts whose tool qualifies (paired G0cs vs G0cw, seed 3), then — only if the play shows settled face changes from flat — planner quota and the face-with-fixture evaluation. Everything measured, nothing named.

## Part C — 3×3 rollout mosaics (both subphases)
Reuse `scripts/v210b/make_videos210b.py` (selection rule: rows reorientation / reposition / repose; columns in-domain / one held-out axis / all held out; per panel successes finished by tick 400 then failures, by trial id) and `video210b.py grid`, adapted to the 2.15 records (`scripts/v215/mosaic215.py`), with a new **slim** style: sidebar shows only the object and tool category names, the trial id with its in-domain / OOD tag, the goal type and the measured status; force annotation reduced to thin arrows with magnitude labels (tool on object, fixture on object); no timing text except the tick. Outputs: `mosaic_ours215c` (2.15), `mosaic_<best 2.15b controller>`; per-slot panel videos in `interesting_results/215/` and `215b/`.

## Schedule (CET)
| window | work |
|---|---|
| 12:20–15:30 | 2.15 main evaluation finishes (≈ 15:10); pom215 trains (GPU); slim style + mosaic script; frozen-candidate audit script |
| 15:30–16:30 | 2.15 close: bench statistics, final MPC pair video, 3×3 mosaic, verdict, page, interesting_results/215, handoff |
| 16:30–19:30 | A1 evaluation (face-with-fixture, 240 trials, paired) and A2 audit; scoop family implementation + smoke + play comparison |
| 19:30–22:00 | scoop in the planner if warranted; mosaics for 2.15b; page 2.15b; handoff, memory |

## Not in scope
Real-robot execution; new world-model architectures; retraining on benchmark trials (never).
