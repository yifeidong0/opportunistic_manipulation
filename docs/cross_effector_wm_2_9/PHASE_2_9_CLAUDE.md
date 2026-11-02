# Phase 2.9 — Fixture-Diverse Play and Multi-Stage Opportunistic Reorientation

> **Execution instruction for Claude Code.** Implement, run, diagnose, improve, and report the experiment within an **up-to-12-hour unattended execution budget**. Do not stop after writing a plan. Start experiments promptly, use checkpoints and resumable jobs, and use the remaining time for failure-driven iterations. The 12 hours are a **hard maximum**, not a justification to waste resources. At the limit, terminate cleanly, save all results, and produce a truthful handoff. Never claim a run completed if it did not.

## 0. Scientific objective and frozen reference

**Research question.** Can learning from interactions in *diverse, passively constraining environments* enable a robot with a parallel-jaw gripper and held objects as effectors to reorient previously unseen objects, especially through multi-contact tipping, pivoting and flipping, without object-specific, tool-specific, goal-specific or fixture-specific scripted solutions?

**Primary goal:** exceed **80% overall success on both the 21 training objects and 15 held-out test objects from Phase 2.8**, using the same eight held tools, goal definitions and core success criterion. The improvement must be accompanied by a material gain in reorientation/tipping, not solely yaw.

**Phase 2.8 reference, from `RESULTS(20261102-222725).md`:**

| Split | Overall | Yaw 90 | Yaw 180 | Reorient |
| --- | ---: | ---: | ---: | ---: |
| Train: 21 objects, 1008 episodes | 757/1008 = 75.1% | 286/336 = 85.1% | 265/336 = 78.9% | 206/336 = 61.3% |
| Test: 15 objects, 720 episodes | 501/720 = 69.6% | 213/240 = 88.8% | 175/240 = 72.9% | 113/240 = 47.1% |
| Privileged simulator-dynamics MPC, test | 602/720 = 83.6% | 229/240 | 213/240 | 160/240 |

To **strictly exceed 80%**, achieve at least **807/1008 train** and **577/720 test**: gains of at least 50 and 76 successful episodes, respectively, relative to Phase 2.8. Those are targets, **not guaranteed outcomes**. Set additional diagnostic targets: reorient >=75% train and >=65% test; yaw 180 must not degrade by more than 3 percentage points. Prefer reorient >=80% on both splits if scientifically achievable, but do not silently redefine the success criterion to achieve it.

**Essential caveat:** The Phase 2.8 report documents post-hoc exclusions of some objects and previous evaluation of eight of the 15 test objects. Do not change the existing object lists, claim the test set is untouched/fully pristine, or tune on the held-out tests. The seven never-before-evaluated Phase 2.8 objects are particularly important as a separately reported subset; repeated evaluation in Phase 2.9 still makes this a reused benchmark. Any genuinely new generalization claim needs a newly locked external test set later.

## 1. Non-negotiable comparability and safeguards

1. Read the actual current code, `SPLIT_V3.json`, `FROZEN_V3.json`, `FINAL_TABLES.json`, Phase 2.8 `HANDOFF.md` and relevant experiment scripts before modifying anything. The report describes the setup but is not a substitute for checking code interfaces. Preserve the existing 21/15/3 train/test/development split and eight held tools; report any missing files or deviations. Do not touch the Phase 2.8 locked source/worktree or overwrite its records.
2. Reuse the **same object-tool-start-goal cells and paired random seeds** for the original Phase 2.8 evaluation when possible: 2 starts x 3 goals per object/tool; 1008 train episodes, 720 test episodes. Preserve goals (yaw 90, yaw 180, stable-pose reorientation), 30° orientation tolerance for 3 ticks, 300-step budget, robot-contact requirement and contact with table/step. Account for invalid starts separately; never improve scores by dropping harder episodes. A changed fixture may affect initial validity: expose this in the tables.
3. **Separate two claims:** (A) *fixed-environment skill gain*: Phase 2.9 model/planner evaluated in the exact Phase 2.8 canonical fixture scenes, directly paired with 2.8; (B) *environment opportunity gain*: 2.9 method evaluated under the new fixture distribution, paired with 2.8 method in those **same new scenes**. Do not compare 2.8 on its old scenes directly to 2.9 in easier new scenes and call it a method improvement.
4. Use training objects and development objects for training, proposal optimization and model selection as the existing protocol permits; **never train, fine-tune, select hyperparameters, perform model-based data collection on, or cherry-pick fixture configurations using the 15 test objects**. Test object geometry/state may be observed at execution as before; it must not become supervised training data. Freeze code/config before final locked test evaluation. Log exact commits, checkpoints, seeds and datasets.
5. Maintain the 2.8 baselines: `ours (WM + outcome + MPC)`, WM-only, outcome-only, random proposals, and privileged simulator dynamics + MPC where feasible. At minimum run **paired 2.8 ours and 2.9 ours** for all new-fixture test scenarios. Report full episode counts, uncertainty intervals with clustering caveats, and per-goal/per-object/per-tool results.
6. Keep simulator geometry and physical assumptions explicit: Phase 2.8 used convex-hull collisions, mass modeled as 300 kg/m^3 of hull volume, and friction ~0.6. Avoid treating large rigid-contact spikes as robot-safe behavior. Declare all changes to physics and use identical physics in paired comparisons.

## 2. Fixture-randomized scene generator (the main new experimental variable)

Create a **general fixture-scene generator** with `n_fixtures in {0,1,2,3}`. The exact same generator must be callable by goal-free play collection, outcome labelling, candidate generation, MPC rollout, evaluation and video rendering. Fixtures are passive, fixed, collision-enabled obstacles/contacts; no fixture motion or grasping/placing them by the robot in this phase. Existing step geometry should remain an explicit reference case.

Parameterize each fixture by a type, rigid 6D pose, dimensions, collision geometry and friction. At minimum cover a straight wall/stop and a raised step/ledge or block; add an edge/rail/corner as composition of the same primitive geometry if simple and robust. Vary **length, height, thickness, x/y workspace position and yaw** continuously, not by a few hard-coded scene names. Use normalized ranges relative to the target object's bounding-box dimensions and the robot's reachable workspace, with absolute feasibility limits. Establish actual numeric ranges from simulation constraints during a short calibrated smoke test; record and justify them in `CONFIG.md` rather than inventing universal values. Also vary separation, relative angle and arrangement for 2–3 fixtures. Include aligned, oblique, opposing, perpendicular and partially enclosing arrangements. Sample 0/1/2/3 fixture counts using a **balanced or deliberately stratified distribution**, not accidental domination by one-fixture easy scenes.

**Randomize the target object's initial SE(3) pose**, especially x/y location and yaw; include feasible stable orientations, different starting distances to the nearest fixture, and initial placement on either side of a step where physically valid. Use a small physically valid settling phase before scoring/collection. Phase 2.8 may already randomize starts: audit the code and extend only missing dimensions while retaining identical old starts for the canonical comparison. Do not create invalid, penetrating, permanently jammed, unreachable, or trivially solved setups merely to boost SR. Apply collision/IK/workspace/goal-achievability checks and log rejection rates. Do not filter out difficult but valid cases on the basis of the learned planner's success.

Make fixture representations **permutation-invariant and variable-cardinality**. Geometry points already enter the Phase 2.8 world model; verify whether fixture points, normal directions, pose/edge features, visibility/occlusion and number of fixtures are actually encoded and used. Use a pooled point/geometry encoder or existing suitable representation with a `fixture_mask` and `n=0` support; no ID-specific embeddings or fixed-slot assumptions. Keep train/test scene distributions fixed and seeded. Reserve held-out fixture dimension/pose bins or configurations in a **secondary OOD-fixture probe**, separate from the original object-OOD split.

## 3. Goal-free play must discover fixture *affordances*, not just fixture collisions

The Phase 2.8 world model used 840,039 goal-free play ticks over 168 object–tool pairs, while the outcome model used 18,774 labelled proposals. Blindly scaling the same uniform primitives is unlikely to solve tipping. Collect **interaction-rich, fixture-diverse play**, emphasizing reachable intermediate states and contact-mode transitions.

Implement a mixture of:

- **Coverage play:** diverse object/tool/fixture geometries, positions, orientations, contact locations, directions, primitive strengths and durations, with coverage counters by relative geometry/contact mode.
- **Contact-seeking play:** sample feasible gripper/held-tool contacts near faces, corners, support edges, fixture-adjacent surfaces and predicted pivot axes. Prioritize physically valid contact and diverse wrenches, without embedding object labels or per-task hand scripts.
- **Transition-seeking play:** explore contact sequences that move the target to a fixture, establish a support/pivot, increase tilt, transfer support to another fixture/table surface, release/settle, and recover from unsuccessful attempts. These are **contact-effect categories for sampling**, not fixed expert trajectories or goal-conditioned flip scripts.
- **Novelty/uncertainty/coverage:** use outcome rarity, geometry-contact coverage and calibrated ensemble disagreement to rank unexplored scenes/interactions; retain random exploration as a control. Prefer previously under-covered high-tilt and contact-switching transitions, but never reward uncontrolled impulses or perpetual near-stuck contacts.
- **Safe continuation:** start from intermediate tilted/edge-supported states obtained by actual simulated play, not solely magically teleported unstable objects. If state resets are used to accelerate learning, tag them, reproduce feasible prefixes when possible, and ablate reset-derived vs physically reachable data.

Log a common trajectory schema: object/tool/fixture point clouds and poses, rigid object state and velocities, robot/effector state, action parameters, contact pairs/normals/forces, support/fixture contact identity, tilt or orientation change, reachability, terminal outcome, and scene seed. Distinguish labels from simulator privileged state used only for supervision from observations used by the planner. Save multi-tick transitions and full episodes, not only one-step actions.

**Coverage diagnostics:** distribution of rotation increments, 30°/60°/90°+ tilt changes, contact transitions (none→tool, tool→fixture, tool+fixture, fixture→table, etc.), viable two-stage reorientations, successful settling on a new stable pose, number of distinct pivot edges, fixture-count bins, and distance-to-fixture bins. Compare to 2.8. More data is not a result by itself: report **successful multi-contact transition density per 1000 simulation steps**, invalid actions, and coverage per compute-hour.

Use a staged curriculum: (i) validated single fixture with high contact/tilt coverage; (ii) mixed 0–3 fixtures with pose randomization; (iii) targeted replay of remaining weak contact transitions. Keep the 0-fixture stratum visible; do not claim fixtures help if they do not beat the same planner without fixtures on paired trials. Add physically grounded *goal relabeling of play* to identify which intermediate tilted states can eventually achieve a different stable pose; use training objects only.

## 4. Models: one-step dynamics, contact outcomes, and optional long-horizon reachability

**World model (WM).** Keep the existing generic, geometry-conditioned cross-object/cross-tool recurrent or autoregressive dynamics pipeline unless diagnostics justify a replacement. Input: observed current object/robot/held-tool state, object/tool/fixture geometry and scene contacts, action parameters (plus history if used); output: future object rigid state and motion, with any contact/uncertainty outputs supported by the implementation. Verify how fixture count/pose and contact-mode transitions enter the model. Train/validate both one-step and free-running 15/30-tick rotation/position errors separately for no-contact, sliding, pivoting, toppling and settling. The Phase 2.8 15-tick rotation errors were 19.8° train, 27.1° development. Prioritize *decision-relevant* error near tipping, not only average state error. Use balanced or importance-weighted batches to prevent yaw/small motions drowning out rare topples. Preserve a matched data-volume control to isolate diversity from quantity.

**Outcome model (OM).** In 2.8 this is **not the world model**: it takes local geometry at contact plus proposed primitive parameters and predicts whether a proposal moves the object, its resulting rigid motion, and force. It was trained from **18,774 labelled proposals** and contributes 25% to candidate ranking (WM 75%). Extend its input with local fixture geometry, proximity/support relation and available contact-mode features; its targets should represent proposal feasibility, displacement/rotation, tilt initiation, maintained pivot and force or other robustness indicators where reliably labelled. It acts as a *fast proposal-effect/risk estimator*, while WM predicts state evolution over a rollout. Measure calibration and top-k recall on successful high-tilt proposals; avoid simply rewarding large rotations if they end in uncontrolled falls.

**Optional new reachability/outcome-value head:** Phase 2.8 proposes learning which intermediate states can *eventually* reach the target from hindsight relabeling. This is distinct from the existing one-primitive OM. If feasible, train a geometry-and-goal-conditioned **multi-step reachability/progress estimator** on actual play/rollout continuations, with positive and negative examples. Define the time horizon and labeling explicitly; avoid mislabeled negatives from weak exploration. Use it only after validating correlation with eventual task success on development trials. Ablate it separately. Do not confusingly rename the existing OM.

## 5. MPC: general multi-stage contact reasoning, without a cube-flip hack

The Phase 2.8 MPC chooses among 24 IK-filtered primitives, with a 75% WM + 25% OM score and replanning. In 2.8, reorientation succeeded on only 113/240 test episodes; earlier diagnostics found many failures **never initiated a tip**, and about 10% of tilt states had one-primitive solutions compared with 47% for yaw. Solve the *planning horizon and reachable intermediate state* problem, not merely contact force prediction.

Retain the general **closed-loop receding-horizon MPC** and develop candidate sequence generation that can consider temporary decreases in instantaneous goal progress. Favor a compute-bounded **two- to three-stage contact-mode beam search / CEM sequence search** from geometric affordances. A candidate stage can bring an object near a support, alter the support/contact mode, rotate about an edge/contact and settle. These are generic action-effect templates inferred from geometry and predicted transitions; **never condition candidate generation on object names, tool names or a special `if goal == flip` / `if cube` branch**. It is acceptable for geometry-and-goal scoring to recognize that a toppling-like transition is needed. Stage count and primitive time scales must be configurable; compare against one-stage 2.8 MPC using matched wall-clock or simulator-step compute.

Candidate generation should explicitly propose tool-object and object-fixture contact sites from **local signed distances, surface normals, feasible wrench directions, support polygon/pivot geometry, and robot IK/collision feasibility**, not hard-coded fixture offsets. Permit approach/contact/push, reposition/recontact, continuation and controlled release. Include proposals that take advantage of 2–3 fixtures, but penalize unproductive jamming, large collision impulses, infeasible robot plans and long detours. Score expected final stable-pose orientation, progress toward promising intermediate states, probability of an achievable continuation, uncertainty, force/impulse risk, and remaining time. Goal-progress shaping must not penalize every necessary intermediate tilt. Use explicit settling predictions or verification in the simulator for the evaluation, not hidden oracle state inside the learned controller.

**Key diagnosis:** measure the oracle gap. For a fixed set of generated candidates, ask the privileged simulator which candidate/sequence actually succeeds (analysis only), then compare to WM/OM selection. Separately compare current 24 candidates with expanded fixture-aware candidate families under a matched compute budget. This separates (a) missing a viable proposal, (b) ranking a viable proposal incorrectly, (c) inaccurate longer-horizon transition prediction, and (d) missing a viable continuation after first contact. Report each failure category. Do not let privileged rollout scoring leak into the learned method.

## 6. Evaluation: full factorial controls, not a single aggregate

**Primary report panels:**

**Panel A — canonical original scenes:** exact 2.8 locked trials, same objects/tools/goals/starts/scenes. Evaluate frozen 2.8 method and frozen 2.9 method; pair outcomes cell-by-cell. This tests whether 2.9 genuinely improves the learned controller on the established benchmark. A >80% claim compared to 2.8 belongs here if achieved.

**Panel B — random fixture scenes:** independent deterministic scene-seed set, stratified by `n_fixtures=0,1,2,3`, fixture type, dimension, pose, initial object pose and goal. Run *both* frozen 2.8 and 2.9 controllers in exactly the same feasible scenes; count failures/invalids explicitly. For overall results, **predefine fixture-stratum weights**, preferably equal by fixture count, so favorable fixture counts cannot be oversampled after inspecting outcomes. If full 1008+720 episodes per stratum exceed the time budget, run a fixed, balanced subset and label sample sizes transparently; do not replace the full canonical panel silently.

**Panel C — affordance/distributional generalization:** separate held-out fixture geometry/pose bins, combined contacts with two/three fixtures, and new object initial-pose bins; report their difficulty and per-goal success. Keep 0 fixtures as the counterfactual to show how much gains depend on the environment. Include clutter/occlusion and fixture-induced IK infeasibility in the invalid taxonomy rather than hiding them.

**Ablations** (on development/training before locked tests; full locked ablations if budget permits):

1. Phase 2.8 learned model + planner on new scenes vs 2.9 full method on same scenes;
2. 2.9 with/without fixture-diverse play (match training sample count);
3. uniform fixture play vs active coverage/contact-transition play;
4. original 24 one-step candidates vs multi-stage candidates (matched compute);
5. WM only, OM only, WM + OM; and optional reachability head on/off;
6. 0/1/2/3 fixtures and varying fixture configurations;
7. with/without randomized starting object pose.

Track success, Wilson 95% interval (and **cluster-aware bootstrap by object and scene group**), paired difference with confidence interval, yaw90/yaw180/reorient, terminal stable state, toppling initiation, continuation after first tilt, violent contacts, infeasible/invalid/no-contact/timeouts, steps per success, compute per decision and per episode, and model prediction/calibration. Report the gap to privileged simulator-dynamics ranking on fixed candidate sets; the baseline's 83.6% is not an upper bound on better candidates or different environments.

**Go/no-go criteria:** >80% on both train and held-out test is the aspiration, but no retuning after final tests. Declare partial success if reorientation materially improves in paired canonical trials yet total SR misses 80%. Declare fixture benefit only when a 2.9 fixture-rich policy improves over its 0-fixture control or the paired 2.8 policy **in the same fixture scenes**, with invalid and force outcomes accounted for. If canonical performance declines while random-fixture performance rises, report a domain-specific tradeoff rather than an overall algorithmic gain.

## 7. Twelve-hour unattended execution protocol

**Start immediately after lightweight inspection.** Create a separate Phase 2.9 worktree/branch and output root (e.g., `results/oplay29/`), preserving all 2.8 checkpoints and frozen tests. Implement a resumable task graph with atomic manifests, run IDs, deterministic seeds, checksum/config snapshots and watchdog for memory/CPU/disk. Check available hardware, concurrent simulation throughput, storage and runtime capabilities; do **not** assume GPU simulation exists or use a login node improperly. Use a scheduler/job allocation where required. Prioritize bounded CPU memory and concurrency, and periodically test restart/resume. Do not pretend to have permissions for arbitrary background execution environments.

**Suggested adaptive wall-clock allocation, counting all work from start:**

| Time (elapsed) | Priority and deliverable |
| --- | --- |
| 0–0.75 h | Audit source & split, calibrated fixture generator, validity/smoke tests, reproduce several baseline episodes. |
| 0.75–3.5 h | Collect stratified fixture-diverse play; continuously monitor actual tip/contact-transition coverage and data quality. |
| 3.5–5.5 h | Retrain/continue WM + fixture-conditioned OM, assess free-running/contact-mode errors and high-tilt outcome recall. |
| 5.5–7.5 h | Implement/evaluate multi-stage generic proposal search; run small dev-only ablations and diagnose missing candidates vs ranking errors. |
| 7.5–10.5 h | Freeze promising variant(s), run paired canonical and new-fixture evaluation, prioritize complete predetermined test matrix over cosmetic extras. |
| 10.5–12 h | Fill missing paired cells, compute uncertainty, curate representative success/failure videos, publish clear artifact, write results/handoff, clean shutdown. |

The allocation is flexible. **If simulations are slower than predicted:** reduce redundant model sweeps and nonessential ablations first; keep fixed seeds and paired evaluation, favor fewer complete cells over scattered partial ones. If a model/variant clearly fails pre-registered development criteria, diagnose and change it once on dev data rather than running an expensive full test. Never cherry-pick favorable seeds. Continue useful autonomous iterations while within 12 hours; do not end after the first mediocre run, but do not claim to run after the environment terminates the job. Log actual elapsed runtime and remaining budget. Stop launching long tasks when insufficient time remains to collect and save outputs. On unexpected crash, OOM or external termination, save reproducible partial work and a single restart command.

Recommended artifact cadence: maintain machine-readable progress/state at every phase boundary and refresh the human-readable report/visual artifact roughly every 30–60 minutes **while the process is genuinely running**. The process must have its own scheduler; a chat response cannot guarantee unattended execution.

## 8. Output requirements: paper-ready evidence, not just a status page

Produce or update:

- `docs/PHASE_2_9_PLAN.md` (this plan, with exact resolved numeric scene ranges and code paths), `docs/PHASE_2_9_RESULTS.md` (results, comparisons, caveats), `docs/PHASE_2_9_DECISIONS.md` (what changed and why), `docs/PHASE_2_9_FAILURES.md` (failure taxonomy and evidence), and a concise `docs/PHASE_2_9_HANDOFF.md` with commands to reproduce and resume. Integrate into repo's existing documentation conventions rather than making redundant files where equivalent sections already exist.
- Machine-readable locked scene/episode manifest, split checksums, all seeds, configs, model checkpoints, proposal/outcome datasets, training logs, evaluation rollouts, full per-object/tool/goal/fixture tables, and success-rate scripts with uncertainty intervals.
- A readable artifact webpage using **researcher-facing names**, e.g., “Phase 2.8: Cross-Object WM + Outcome Model + One-Step MPC”, “Phase 2.9: Fixture-Diverse WM + Outcome Model + Multi-Stage MPC”, “Simulator-Dynamics MPC (Privileged)”. Define each method in one sentence. Display canonical and novel-fixture evaluations **separately**, large overall and reorient SRs, confidence intervals, fixture-count stratification, ablations, wall time, validity and force warnings, provenance, and a fair negative-results section.
- Qualitative side-by-side **same scene/seed** short videos for: success due to one fixture, success due to multiple fixtures, failure without fixture, counterexample where fixtures hurt, learned vs simulator choice, and a reorient failure that never tips. Overlay object/fixture geometry, proposed and actual contacts, stage and predicted vs actual pose, without cluttering the view. Verify links/videos actually work. Do not curate only successes.
- A short paper-style summary (motivation; geometry-conditioned fixture-diverse goal-free play; learned WM + OM; multi-stage MPC; experimental claims and exact caveats), plus three concrete evidence-driven next experiments.

**Final answer in execution log:** what was run, how many hours, actual object/fixture/goal counts and seeds, best frozen method and commit, whether both >80% goals were met, where improvements came from, what still fails, and one-line restart command. No unsupported percentage claims and no silent changes to denominators.

## 9. Scientific priorities if results stay below 80%

Classify every difficult reorient failure before spending more compute:

- **No viable initiation proposal:** enhance geometry/wrench-informed contact sampling, coverage of supported pivots and tool reachability, not the WM size.
- **Viable proposal but incorrectly ranked:** improve OM calibration and WM decision-regret at tilt events, add counterfactual labels on training objects, recalibrate uncertainty.
- **First tilt succeeds but no continuation:** extend sequence planning and train long-horizon reachable-state guidance from replay; prevent immediate greedy yaw/settling optimization.
- **Fixture creates jams/unstable falls:** adjust contact and risk score, discover safer alternative approach, and quantify which fixture geometries harm rather than help.
- **OOD geometry/pose failure:** revisit invariant fixture representation and relative-geometry coverage; inspect object/tool/fixture proximity and sparse contact samples.

Do **not** increase model size or play length by default if evidence points to a proposal/planning bottleneck. Do **not** inject an explicit cube-flip maneuver, object-class rules, test-set-driven fixture placement, or hidden simulator oracle in the learned controller. Aim for strong performance, but preserve the scientific generality, rigor and reproducibility of the result.
