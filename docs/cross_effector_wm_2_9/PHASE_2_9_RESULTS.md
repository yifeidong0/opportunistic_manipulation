# Phase 2.9 results: fixture-diverse play and reorientation of unseen objects

Updated 2026-11-03 09:51 CET. **Status: final.** Run started 2026-11-02 23:43, all evaluation finished 09:48 (10.1 h of the 12 h budget). Page: https://claude.ai/artifact/T8imnudU74FsyyXvoWq1PR. Instruction: `PHASE_2_9_CLAUDE.md`. Written for a robotics researcher who has not followed the internal phases; all numbers are measured in simulation (ManiSkill 3, CPU PhysX, xArm7 holding one of 8 tools).

## Verdict

**Both bars are missed and the phase does not improve on Phase 2.8.** The frozen Phase 2.9 controller reaches 489/720 (67.9 %) on the 15 test objects and 735/1008 (72.9 %) on the 21 training objects of the Phase 2.8 benchmark, against 501/720 and 757/1008 for Phase 2.8 on the same trials (bars 577 and 807). In new scenes with 0-3 random fixtures it is level with Phase 2.8 as well. Five times more interaction data, with ten times more labelled tips, made the world model better at predicting tips (error at 30 ticks 53 to 45 deg) but no model trained on it beat the Phase 2.8 models in closed loop on development objects, so the frozen controller keeps the Phase 2.8 models. Partial success criterion (paired reorient gain on the step benchmark) is not met either: reorient 114/240 against 113/240.

## Question and hypothesis

Can interaction in diverse passive fixture scenes let a robot with a held tool reorient unseen objects, especially by tipping, without object-, tool-, goal- or fixture-specific scripts? Hypothesis (plan, written before data): Phase 2.8 reorient failures are ranking failures on rare tips, and ten times more labelled tips with settled outcomes, plus two-stage search, would fix the ranking. Result: falsified for this method and budget; see Failures.

## Method

### Frozen controller (`FROZEN_29.json`, frozen 06:50 before any Phase 2.9 test-object run)

| Component | Phase 2.9 frozen | Phase 2.8 |
|---|---|---|
| Observation | object pose and twist, tool pose, scene boxes, object and tool geometry | same |
| World model (tick-by-tick prediction) | Phase 2.8 model `results/oplay28c/wm/a`, 75 % of the score | same |
| Outcome model (whole push, one forward pass) | Phase 2.8 model `results/oplay28c/pom/p`, 25 % | same |
| Proposals | 24 contact primitives, rotation-following contacts and rising pushes, filtered by the arm's inverse kinematics | same |
| Execution: force reflex | backs off when the median force over the last 3 control ticks exceeds 45 N | backs off on each tick's force |
| Execution: retry | a push that gained at least 10 deg toward the goal and then lost at least 5 deg is tried again with 1.4x and 1.9x the push length or arc, at most twice, ahead of model scores | none |

Both added rules read measured quantities only (contact force, goal error); no name, goal class or simulator state enters.

### What Phase 2.9 built and tested but did not freeze

- **Fixture-scene generator** (`envs/scenes29.py`, `configs/phase29/scenes.json`, `CONFIG.md`): 0-3 walls, steps, blocks, rails; continuous size, pose and friction; arrangements aligned, opposing, perpendicular, oblique, enclosing, corner plus block; reserved bins for Panel C.
- **Interaction collection** (`play/play29.py`): at each decision about 8 proposals are simulated from one saved state and the object continues from one outcome, so tilted and leaning states are reached by contact. Labels include the settled pose after the tool leaves. Mixture of coverage, planner-distribution and fixture-affordance proposals; active selection by the Phase 2.8 outcome model's predicted tilt and disagreement; uniform control round.
- **Two-sided outcome model with a goal head** (`models/om29.py`): stay and tip heads with a tip probability, a goal-conditioned head trained on hindsight goals, a physics-derived tipping-lever input, any number of fixture boxes.
- **World models** `w1`, `w2`, `w3`, `wf` (`models/train28.py` with fixture sets and shards).
- **Planner options** (`planning/mpc29.py`): fixture affordances, outcome-ranked pool, second stage, waiting for rest, retry.

## Data

| Round | Scenes | Selection | Ticks | Labelled pushes | Tips |
|---|---|---|---|---|---|
| f1 | 1 random fixture | active | 944,724 | 21,039 | 1,913 |
| c1 | Phase 2.8 step | active | 1,161,716 | 26,014 | 3,048 |
| f2 | 0-3 random fixtures | active | 984,977 | 21,965 | 1,938 |
| g | 0-3 fixtures, two stretched copies of each training object, 8 more held tools | active | 471,194 | 10,008 | 1,038 |
| u1 | 0-3 fixtures | uniform (control) | 381,717 | 9,055 | 649 |
| total | | | 3,944,328 | 88,081 | 8,586 |

Tip = settled tilt above 25 deg. Phase 2.8: 840,039 play ticks, 18,774 labelled pushes. Training objects only; development objects collected separately (dv, dc, d2) for tests. Stretched copies settle physically from the original's stable poses (approximation, noted in DECISIONS 12).

## Results

### Step benchmark (Panel A): the Phase 2.8 cells, unchanged

Success: within 30 deg of the goal for 3 ticks, within 300 control ticks, after robot contact, touching table or fixture. Interval: 95 % bootstrap over objects and cells (Wilson in `TABLES.json`).

| Test objects (15) | Success | Interval | Yaw 90 | Yaw 180 | Reorient | Invalid starts |
|---|---|---|---|---|---|---|
| Phase 2.9 frozen | 489/720 (67.9 %) | 61.7-73.5 | 207/240 | 168/240 | 114/240 | 21 |
| Ablation: without retry (median reflex only) | 494/720 (68.6 %) | 62.9-73.8 | 209/240 | 173/240 | 112/240 | 22 |
| Phase 2.8 | 501/720 (69.6 %) | 63.5-75.1 | 213/240 | 175/240 | 113/240 | 22 |
| Simulator dynamics + MPC (privileged, Phase 2.8 run) | 602/720 (83.6 %) | 79.4-87.6 | 229/240 | 213/240 | 160/240 | 22 |

Paired over the same trials: Phase 2.9 489/719 against 501/719, -1.7 points (cluster interval -4.6 to +1.0), 31 trials only Phase 2.9 solved, 43 only Phase 2.8. Without retry: -1.0 points (-3.5 to +1.5). Neither execution change helps on test objects.

| Training objects (21) | Success | Interval | Yaw 90 | Yaw 180 | Reorient |
|---|---|---|---|---|---|
| Phase 2.9 frozen | 735/1008 (72.9 %) | 67.3-78.4 | 283/336 | 256/336 | 196/336 |
| Phase 2.8 | 757/1008 (75.1 %) | 70.0-80.2 | 286/336 | 265/336 | 206/336 |

Paired: 733/1006 against 755/1006, -2.2 points (-4.8 to +0.2), 41 and 63 discordant. Per object and tool: `TABLES.json` (`per_object`, `per_tool`).

### Fixture scenes (Panel B), both controllers on identical scenes

Subset declared before any result (FROZEN_29.json): test objects, start 0, the first two tools of each object, 3 goals, fixture counts 0-3 in equal numbers; training objects, start 0, first tool. Invalid starts excluded from both sides of each pair.

| Test objects | Phase 2.9 | Phase 2.8 | Only 2.9 / only 2.8 | Difference, points (interval) |
|---|---|---|---|---|
| 0 fixtures | 62/85 | 61/85 | 3 / 2 | +1.2 (-7.0 to 8.1) |
| 1 fixture | 60/86 | 58/86 | 4 / 2 | +2.3 (-4.5 to 8.4) |
| 2 fixtures | 49/86 | 44/86 | 10 / 5 | +5.8 (-7.2 to 18.3) |
| 3 fixtures | 33/88 | 33/88 | 7 / 7 | 0.0 (-10.0 to 10.0) |
| all, equal numbers | 204/345 | 196/345 | 24 / 16 | +2.3 (-0.9 to 5.5) |

| Training objects | Phase 2.9 | Phase 2.8 | Only 2.9 / only 2.8 | Difference |
|---|---|---|---|---|
| 0 / 1 / 2 / 3 fixtures | 41/62, 35/61, 33/62, 27/61 | 42/62, 40/61, 35/62, 26/61 | 10 / 17 in all | all: 136/246 against 143/246, -2.8 (-6.6 to 1.2) |

Fixtures hurt both controllers: Phase 2.9 test success falls from 73 % with no fixture to 38 % with three. Neither controller uses fixtures deliberately; more fixtures mean blocked tool paths, pinned objects and longer episodes (mean ticks 158 with no fixture, 238 with three). A fixture benefit, as the instruction defines it, is not shown.

### Reserved fixture bins (Panel C)

Test objects, one tool, fixtures sized and turned only inside the reserved bins: Phase 2.9 81/129, Phase 2.8 79/129 (4 and 2 discordant); 1, 2, 3 fixtures: 31 vs 30, 28 vs 28, 22 vs 21 of 43.

### World-model accuracy

Free-running prediction from the first logged state under the logged actions, 2,320 rollouts on the 3 development objects, split by what really happened; rotation error deg / centre-of-mass error cm. `wm_err29.py`, records `results/oplay29/wm_err`.

| Model | Stayed, 10 ticks (1835) | Stayed, 30 (870) | Fell back, 30 (140) | Tipped, 10 (192) | Tipped, 30 (105) |
|---|---|---|---|---|---|
| No motion | 10.9 / 1.46 | 11.5 / 1.72 | 22.9 / 2.14 | 49.8 / 2.73 | 69.5 / 4.34 |
| Phase 2.8 `a` | 7.5 / 0.75 | 11.7 / 1.62 | 21.3 / 1.91 | 39.9 / 1.49 | 53.1 / 2.63 |
| `w1` (+ f1) | 7.8 / 0.73 | 11.0 / 1.43 | 20.7 / 1.80 | 40.6 / 1.47 | 54.8 / 2.55 |
| `w2` (+ f1, c1) | 7.6 / 0.70 | 10.6 / 1.33 | 20.4 / 1.77 | 41.0 / 1.46 | 55.8 / 2.53 |
| `w3` (+ f1, c1, tips weighted 10x, 30-tick training) | 8.9 / 0.77 | 13.0 / 1.46 | 21.9 / 1.78 | 33.6 / 1.38 | 44.6 / 2.49 |
| `wf` (w3 fine-tuned on all data, tips 4x) | 8.4 / 0.75 | 12.1 / 1.41 | 21.8 / 1.78 | 34.2 / 1.35 | 45.3 / 2.46 |

After 10 ticks every model beats no motion; after 30 ticks rotation of objects that do not tip is no better than no motion, position stays better; at 60 ticks rotation is slightly worse than no motion. Tip weighting cuts tip error by about 8-11 deg and over-predicts motion when the object stays. Forcing the tool to its logged pose (83-rollout sample) lowers rotation error at 30 ticks from 12.0 to 10.2 deg: the object's contact dynamics, not the tool's drift, carry most of the error.

### Development suite (training objects at reserve starts plus 3 development objects; no test object)

| Run | Change | Variant | Comparison | Only variant / only comparison |
|---|---|---|---|---|
| rm | Phase 2.8 + median reflex | 121/161 | Phase 2.8 117/161 | 10 / 6 |
| m1 (frozen) | rm + retry | 123/161 | Phase 2.8 117/161 | 13 / 7 |
| m2 | m1 + arc servo + follow-through | 35/54 | Phase 2.8 41/54 | 3 / 9, stopped |
| m3 | m1 + fixture proposals 20 % | 106/146 | m1 110/146 | 11 / 15 |
| m4 | m1 + wait for rest | 89/123 | m1 93/123 | 4 / 8 |
| s1 | goal head o1 + world model w1 | 110/157 | Phase 2.8 113/157 | 14 / 17 |
| s2 | goal head o1 + world model a | 111/157 | Phase 2.8 114/157 | 8 / 11 |
| q0 | goal head alone, early | 89/148 | Phase 2.8 110/148 | 10 / 31 |
| m1w3 | m1 with world model w3 | 107/157 | m1 118/157 | 7 / 18 |
| m1wf | m1 with world model wf | 111/158 | m1 119/158 | 9 / 17 |

The +6 of m1 on development trials did not carry over to test objects (-12 there).

Decision test on frozen candidate sets (proposals simulated from one saved state, development objects, `regret29.py`): reach rate of the top pick on tilt goals that some proposal reaches: Phase 2.8 outcome model 44 %, goal head trained on round f1 53 %, random 31 %; on the planner's own proposal distribution (run o1_d) the goal head did not beat the Phase 2.8 model.

## Failures

Counted trials by outcome (`FAILURES.json`, `failures29.py`; first matching class):

| Outcome | Step test 2.9 | Step test 2.8 | Step train 2.9 | Step train 2.8 | Fixture test 2.9 | Fixture test 2.8 |
|---|---|---|---|---|---|---|
| Success | 489 | 501 | 735 | 757 | 204 | 197 |
| Reorient never tipped (tilt never above 30 deg) | 69 | 78 | 66 | 82 | 45 | 51 |
| Tipped, wrong pose or not held | 52 | 42 | 63 | 34 | 21 | 18 |
| Yaw goal knocked over | 83 | 74 | 100 | 100 | 27 | 30 |
| No progress | 14 | 10 | 15 | 8 | 31 | 36 |
| Close but not held | 4 | 4 | 5 | 5 | 10 | 6 |
| Lost / safety stop / no contact | 9 | 11 | 24 | 22 | 8 | 8 |
| Invalid start | 21 | 22 | 48 | 50 | 14 | 14 |

The execution changes trade failures: fewer reorient trials that never tip (69 against 78), more tips that land wrong (52 against 42) and more yaw trials knocked over (83 against 74). Reorient failures concentrate where an object only just tips before it slides (tipping ratio 0.6 H / margin between 1.2 and 2): one proposal in twenty works there; Phase 2.8 development runs show learned ranking at 28 % against simulator ranking at 69 % in that band. Details and earlier diagnostics: `PHASE_2_9_FAILURES.md`.

## Videos (on the page)

- **3x3 overview** (`results/oplay29/clips/mosaic`, script `scripts/v2/mosaic29_select.py`, `mosaic29_render.py`, manifest `manifest.json`): six training panels (step yaw, step reorient, 0, 1, 2, 3 random fixtures) and three test panels (step, 0-1 fixtures, 2-3 fixtures with reserved sizes), 15 successes then 5 failures each from counted locked trials of the frozen controller; two panels are one success short (14 + 5). Each episode is a rendered re-run, shown only if it reproduced the counted outcome and action count.
- **Planner at work** (`scripts/v2/mpc_viz29.py`, runs `results/oplay29/clips/mpcviz`): all 24 proposals' tool paths per decision coloured by cost, the chosen one, the world model's predicted end pose and the goal pose, beside the measured and predicted goal error. In the reorient failure the world model predicted no tipping proposal at any of 9 decisions (best predicted error 79-90 deg).
- **Same scene under both controllers** (`scripts/v2/same_scene29.py`), with the goal pose outlined.
- **World model against the simulator, 5.7 min** (`results/oplay29/clips/wm5.mp4`): model wf, 26 rollouts on development objects and 26 on training objects and stretched copies.
- **Interaction data, 2.5 min** (`results/oplay29/clips/play`).

## Limits

- Simulation only. Convex-hull collision; mass 300 kg/m3 of hull volume; friction 0.6 (fixtures 0.45-0.75) is an estimate. Turning rendering on (it adds visual-only actors) changed the outcome or action count of 29 of 234 mosaic re-runs and 1 of 16 same-scene re-runs, mostly in scenes with fixtures: contact-rich outcomes are sensitive to small numerical differences. Counted results come from runs without rendering.
- The test set is reused; 8 objects were evaluated before Phase 2.8 and all 15 in Phase 2.8. Panel C bins are new for fixtures, not for objects. No new generalization claim.
- Panels B and C cover a declared subset (start 0, one or two tools).
- Not run: world-model-only, outcome-model-only, random and simulator ranking with the Phase 2.9 controller; the Phase 2.8 runs of those on the step benchmark are the reference. The matched-data comparison of fixture-diverse against canonical-only play was not run as a closed-loop test because no model trained on Phase 2.9 data entered the frozen controller.
- Novelty against recent literature was not re-checked in this phase.
- Lost work: 64 jobs at 04:23-04:43 when a full GPU prevented simulator start-up (rerun or dropped, DECISIONS 15); a clean machine reboot at 02:55 (resumed from disk).

## Paper-style summary

*Motivation.* Robots holding tools can reorient objects by tipping them against the table, a step or a wall, but which contact tips an object is a near-threshold physical question. *Approach.* We collected 3.9 million ticks of interaction in procedurally generated scenes with 0-3 passive fixtures, labelling each decision's proposals by simulation and continuing from real outcomes; trained a geometry-conditioned world model and a two-sided, goal-conditioned outcome model; and evaluated a closed-loop proposal MPC on 1,728 benchmark trials and 720 fixture-scene trials. *Findings.* (1) Learned prediction of tips improves with tip-weighted data (8-11 deg at 30 ticks) but stays far from accurate, and long-horizon rotation is no better than predicting no motion. (2) Better tip prediction does not yield better reorientation: every planner with the new models lost to the previous ones on development objects. (3) Random passive fixtures halve success; a planner that does not reason about them is hindered more than helped. (4) Execution-level changes (a steadier force reflex, retrying a contact that nearly tipped the object) trade failure modes and leave success unchanged. *Caveats.* Simulation, reused test set, subset panels.

## Next experiments, by expected information

1. **Decision-level evaluation of tip ranking.** The goal head ranked tips better offline but not in closed loop. Label the planner's own decision states in the marginal tipping band by simulation (shadow mode) and require a reach-rate gain there before any closed-loop run. Go if reach rate on 300 such states rises from about 5 % per proposal choice to 20 %.
2. **Fixture-aware feasibility before fixture use.** Success halves from 0 to 3 fixtures. Classify fixture-scene failures (tool blocked, object pinned, path through fixture), add a learned or geometric fixture-collision risk to proposal scoring, and measure the 3-fixture stratum on 200 paired trials.
3. **Event-structured world model.** Predict a support change as a discrete event and the motion given it, with matched data and capacity, judged by the 30-tick table above, before more data.

## Reproduction and provenance

- Branch `nov_3_fixture_play_2_9`. Locked evaluation from worktree `../om_locked_29` (commit 6ec4945; FROZEN_29.json and job lists copied in). Phase 2.8 records `results/oplay28c/final` reused for the step benchmark (same cells, starts and seeds).
- Records: `results/oplay29/final/{A,B,C}/{ours29,ours28,rm29}`; tables `TABLES.json` (`scripts/v2/tables29.py`); failures `FAILURES.json`; scenes `PANELS.json` (sha in file); models `results/oplay29/{om,wm}`; data `results/oplay29/play/{f1,c1,f2,g,u1,dv,dc,d2}`; videos `results/oplay29/clips`.
- Resume or rerun anything: `bash scripts/v2/resume29.sh` (play), and in `../om_locked_29`: `python scripts/v2/pending29.py --write jobs/p.txt jobs/p29_eval_locked.txt` then the queue; see `PHASE_2_9_HANDOFF.md`.
- Tests: `python -m pytest tests/test_phase29.py` (12 pass).

## Delivery checklist

1. Two-minute read: Verdict and the page's first screen. 2. Novelty: limits state that related work was not re-checked. 3. Records: every number above comes from `TABLES.json`, `FAILURES.json` and the run directories; denominators shown. 4. Failures and unsuccessful variants: Failures, Development suite, DECISIONS. 5. Tests: `tests/test_phase29.py`; kill test and a real reboot both resumed from disk. 6. Videos: replays of logged data, and same-scene re-runs shown only when they reproduce the counted trial. 7. Next experiments ranked above. 8. Handoff: `PHASE_2_9_HANDOFF.md`.
