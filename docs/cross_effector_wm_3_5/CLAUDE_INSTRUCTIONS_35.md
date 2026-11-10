# Phase 3.5 — Contact-mode control, graph-guided learning, and tool–grasp selection

Prepared: 2026-11-10. Status: execution instructions; Phase 3.5 experiments have not been run by preparing this document.

Budget: **15 hours of wall-clock time from the start of Claude Code's execution session**, including implementation, collection, training, evaluation, analysis, and artifacts. Immediately record the start time and absolute deadline in `RUN_LOG_35.md` and `HANDOFF_35.md`. This document is the authoritative assignment derived from the user's conversation. Execute it; do not spend the session producing another proposal.

## 1. Assignment and required outcomes

Improve manipulation performance by combining the strongest applicable mechanisms from earlier phases under a **fixed tool-to-gripper transform**. Establish reliable contact-mode transitions, collect new data around successful and failed transitions, learn both short-horizon dynamics and skill outcomes, and use them for manipulation and tool/grasp selection.

The requested pipeline is:

```text
Frozen tool geometry + grasp transform + object/fixture geometry
                              ↓
Contact-closed teacher and baseline controller
                              ↓
G0c graph-guided play + failure-boundary practice + on-policy collection
                              ↓
New tick-level world model + skill-level outcome model
                              ↓
Graph search over approach → fixture contact → pivot/tip → release
                              ↓
Local WM MPC + contact-closed execution and measured mode verification
                              ↓
Tool category/instance and grasp-pose selection over a broad catalog
                              ↓
Matched full-scale evaluation, analysis, and 3×3 research artifact
```

Required work:

1. Smoke-test **6 tools × 4 distinct grasps × 6 object categories × with/without fixture**. Cover all 288 configuration/context cells, then use a separately declared development set for tuning and confirmation.
2. Remove physical grasp acquisition and tool-in-gripper slip prediction from the Phase 3.5 main pipeline. Use a fixed, declared `T_GT` throughout an episode.
3. Implement a blocker-assisted tipping skill with feedback on actual contact, normal force, object rotation, and support-point motion.
4. Adapt the Phase 2.13/2.14 graph collection machinery, especially G0c continuation, and add sampling around failure boundaries and on-policy states.
5. Recollect play in the new environment and train a new WM and outcome model. Run MPC using the newly collected trajectories and model checkpoints.
6. Implement bounded search over contact-mode skill chains. Evaluate whether it improves face changes and joint pose tasks.
7. Audit non-convex tool collisions; enable scoop/lever families only after physical feasibility is demonstrated with the actual collision representation.
8. Evaluate on the broadest appropriate historical benchmark, with dozens of tools/objects, and run tool and grasp selection over that broad suite. Do not substitute the Phase 3.4 four-tool catalog for this requirement.
9. Produce a reproducible report, local research webpage/artifact, and native-resolution 3×3 mosaics from counted evaluation episodes.

Pursue measurable improvement; do not promise a particular success rate. A failed hypothesis must remain visible. Use development evidence to choose the final configuration, and finish the broad evaluation even when the gain is small.

## 2. Read first; preserve the experimental lineage

Read `CLAUDE.md`, applicable `AGENTS.md`, current repository orientation, active resource-guard instructions, and the following references. Audit live source/configuration before relying on reports.

| Purpose | References |
|---|---|
| Graph continuation and transfer | `docs/cross_effector_wm_2_13/DECISIONS_213.md`, `docs/cross_effector_wm_2_14/METHOD_214.md`, `DECISIONS_214.md`, `RESULTS_214.md` |
| Graph code | `scripts/v213/play213.py`, `scripts/v214/play214.py`, `src/opportunistic_play/graph213/`, `src/opportunistic_play/graph214/stats.py` |
| Outcome models and candidate ranking | `docs/cross_effector_wm_2_8/PHASE_2_8_RESULTS_AND_PIPELINE.md`, Phase 2.9/2.10 decisions, `src/opportunistic_play/models/pom28.py`, `src/opportunistic_play/bench210b/value210b.py` |
| Wedge/lever lessons | `docs/cross_effector_wm_2_15/RESULTS_215.md`, `docs/cross_effector_wm_2_15b/RESULTS_215B.md`, `src/opportunistic_play/play/wedge215.py` |
| Physical-tool environment and geometry | `src/opportunistic_play/envs/physical_tool.py`, `src/opportunistic_play/configs/phase32_tools.yaml`, `docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json` |
| Latest controller, failures, and WM | `docs/cross_effector_wm_3_3/REPORT_33.md`, `REPORT_33_R2.md`, `CONTROLLERS_33.json`, `src/opportunistic_play/planning/mpc33.py`, `src/opportunistic_play/models/wm31.py` |
| Configuration selection | `docs/cross_effector_wm_3_4/METHOD_34.md`, `REPORT_34.md`, `scripts/v34/` |
| Broad historical suites | `docs/cross_effector_wm_2_5/RESULTS.md`, `docs/cross_object_2_8b/SPLIT_V3.json`, `docs/cross_effector_wm_2_10/MANIFEST_official_v2.json`, `docs/cross_effector_wm_2_11/MANIFEST_210B_official.json` |
| Latest benchmark bridge | `docs/cross_effector_wm_3_2/MANIFEST_32.json`, `docs/cross_effector_wm_3_3/BENCH01_33.json` |

Inspect current branch, dirty changes, active jobs, CPU/GPU availability and disk capacity. Preserve unrelated work and immutable historical results. Implement phase-specific changes under `scripts/v35/` and suitable versioned modules/configuration; avoid changing the behavior of historical jobs through global defaults or import-time monkey patches.

### Historical evidence to carry forward accurately

- Phase 3.3 a1 is W32 plus the `arc_tip` correction. Keep the contact-point/TCP offset correction in all relevant baselines.
- Phase 3.2 play uses uniform branch selection and random continuation; storing a `graph` field does not make its collection graph-guided.
- Phase 2.13's G0c continuation was the simplest retained graph mechanism. Phase 2.14 replicated its coverage/face-change benefits. Archive restoration and raw transferred actions did not establish an advantage over G0c.
- Phase 2.14's later Gv transferred **state usefulness statistics** and improved in-category exploration, but the gain did not transfer to held-out categories. The initial `METHOD_214.md` does not cover all later extensions; read the decisions and actual code.
- Better graph exploration did not establish better downstream task success in Phase 2.14. Test both links again here.
- POM/value ranking sometimes helped, but stale models suppressed rare useful proposals. No model receives automatic authority to prune all candidates of a promising skill family.
- Wedge play produced useful tipping events; this did not by itself improve MPC success. Flat starts often require preparation followed by tipping.
- Several Phase 3.3 alternatives were screened on small samples, sometimes before the arc fix. Treat them as inconclusive in that setting, not universally disproven.
- The Phase 2.15b convex-hull limitation is historical. The Phase 3.2 grasp bank already declares `coacd` for some tools. Verify the **actual loaded physics shapes** before claiming a new geometry fix.
- Phase 3.4 showed weak task-specific configuration ranking. Its physical grasp outcomes and drop labels are not matched training labels for this new rigid-attachment setting.

## 3. Experimental setting: frozen grasp and contact semantics

### 3.1 Fixed tool attachment

Define `T_GT` explicitly: verify code convention, units, quaternion ordering and multiplication direction. If it maps tool coordinates into the gripper frame, enforce `T_WT = T_WG T_GT`.

Initialize the selected tool at its specified transform at episode reset, with collision-free robot/gripper configuration. Use a true rigid attachment or validated locked constraint; preserve tool collisions and reaction forces. Do not perform physical acquisition followed by freezing: the user explicitly removed the acquisition problem. Existing `attachment="frozen"` code may still acquire first and therefore requires adaptation.

The same tool mesh, grasp transform, collision geometry, mass properties, robot, safety policy and task budget must be used across compared Phase 3.5 controllers. Do not numerically reposition a target object during manipulation. Check relative-transform invariance under loaded contact and label constraint drift as an implementation/physics error.

Remove from the main model and score:

- Relative tool-to-gripper motion prediction, slip loss and slip penalty.
- Acquisition reliability, transport survival and grasp-drop probability.
- Regrasp/reseat behavior, retention-based termination and physical-grasp screening as an eligibility requirement.

Retain geometry-based grasp eligibility: gripper intersection, exposed working part, robot reach, table clearance and collision feasibility. Historical physically unsuccessful grasps may be admissible here if they satisfy the declared frozen-mount geometry rules. Mark this explicitly as an idealized attachment assumption.

Keep old models only as labeled references. A W32 adapter may clamp relative motion to zero for the matched legacy baseline; the new WM should be trained with a frozen-tool state and output schema, not present a disabled slip head as a new prediction target.

### 3.2 What “slippage” means in this phase

The user's failure-boundary request remains central, but distinguish three interfaces:

| Interface/event | Treatment |
|---|---|
| Tool slipping in gripper or falling out | Eliminated by the frozen attachment; no prediction head or reported mitigation claim |
| Tool contact patch sliding off the target object | Measure, predict, collect matched failure/recovery examples and control it |
| Object sliding at the intended fixture/table pivot | Measure and control; central failure mode for tipping |
| Object falling back after a transient tip | Label separately from successful settled face change |
| Target object leaving table/workspace | Retain as object-loss/safety failure |

Replace the requested “tool about to slip out vs retained” pairs with **contact-maintained vs contact-lost** and **pivot-held vs support-sliding** pairs. If using a probability named `P(loss)`, specify whether it means contact loss or target-object loss; do not call either tool drop.

### 3.3 Task and fixture rules

Use reorientation, repositioning and joint pose goals. Preserve 30° orientation/3 cm position tolerances, masks, velocity-based settling and 3 settled-tick dwell where compatible with the historical evaluator. Use 600 control ticks as the default episode cap, verify the control timestep, and report simulated seconds. All preparation, recovery, release and settling consume the cap.

Evaluation uses **0 or 1 fixture**, and the standing geometric exclusion of thin lying boxes being stood upright remains active. Apply exclusions before any outcomes and report counts by reason. A fixture may be a low step, wall or rotated single box. A tall wall is not automatically a valid over-edge tipping support.

Fixture setup is external before the episode. The controller may move the object to the support through charged interaction; it may not relocate a fixture during an episode unless an explicitly separate implemented experiment does so. Do not change friction, object properties or success tolerances to obtain gains.

## 4. Smoke, development, and full-scale manifests

### 4.1 Required 288-cell smoke coverage

Choose 6 tools spanning useful geometry. A starting shortlist is screwdriver, hammer, spatula, spoon, fork and mug; substitute using asset/geometry availability before outcomes and record the reason. Select 4 distinct fixed transforms per tool using exposure, approach direction and lever-arm diversity, without success labels. Avoid near-duplicate transforms. Category metadata may organize the catalog; the shared policy should consume geometry and transform rather than hard-coded tool names.

Select 6 genuine object categories from the existing catalog, spanning flat/compact/elongated/irregular geometry. Morphological bins are additional annotations, not substitutes for semantic category counts. If there is one object instance per category, say so and do not claim instance generalization within category.

Construct all `6 × 4 × 6 × 2 = 288` cells, each with no fixture and one fixture context. Use deterministic development seeds and a declared distribution of valid face/yaw/position goals. With-fixture cells rotate among low-step, wall and rotated-wall recipes; select recipes from geometry before observing success. Face-transition probes receive priority, but include reposition/yaw regression checks.

Run the legacy frozen baseline and new teacher/executor on matched smoke cells. Smoke is implementation and coverage evidence, not a powered efficacy result. Record impossible grasp/contact paths rather than replacing them after seeing outcomes. Every cell must end with a saved result or explicit initialization/infeasibility status.

### 4.2 Development and transfer separation

Freeze tool, grasp-family, object-instance/category and scene-seed splits before collection. The six smoke tools/objects are development-exposed. Keep all sibling counterfactual branches and windows from a scene in the same train/validation/test partition. Keep a separate face-heavy confirmation set, preferably at least 100 paired valid tasks, if throughput permits. Do not select among many variants on 6–10 trials.

Declare “unseen” relative to **all training inputs**, including graph statistics, teacher replay, outcome labels and WM pretraining. A historical test object already used for training in a later phase is not pristine OOD. If past exposure cannot be ruled out, use “held out from Phase 3.5 training” and list the known history.

### 4.3 Recover the largest appropriate historical suite

Observed repository inventories when this instruction was prepared:

| Manifest/study | Raw scope before current filtering |
|---|---|
| Phase 2.5 | 50 tool instances in its tool-scaling study; not a broad cross-object benchmark |
| Phase 2.10 `MANIFEST_official_v2.json` | 1,440 trials, 14 tool IDs, 36 object IDs |
| Phase 2.10b `MANIFEST_210B_official.json` | 1,080 trials, 20 tool IDs, 36 object IDs |
| Phase 3.2 `MANIFEST_32.json` | 1,176 trials, 17 tools, 15 objects |
| Phase 3.3 `BENCH01_33.json` | 710 trials, 17 tools, 15 objects |

Audit these plus any larger available suite at execution time. Report tool instances, semantic categories, object instances/categories, grasp transforms, fixture types and trial counts separately. More trials and more asset diversity are different definitions of “largest.”

Use the **20-tool/36-object Phase 2.10b suite as the default broad historical core**, preserving its scenes/goals/IDs where valid under current rules. Also audit the 1,440-trial Phase 2.10 suite; if it supplies additional valid breadth, add a deduplicated, explicitly identified extension. Rebuild a Phase 3.5 manifest with current fixture/goal filters and rigid attachment. Re-run baselines under the same new setting; old physical-grasp or old-collision success rates are contextual only.

Build the tool catalog from the union of compatible historical assets, targeting the historical **50-tool scale** where assets load correctly. Use four geometrically distinct fixed grasps per eligible tool. At minimum cover every usable tool in the broad historical core. Do not exclude a tool merely because its manipulation success is low. Record missing assets, invalid geometry and grasp infeasibility before outcomes.

The full study has two complementary suites:

1. **Controller benchmark:** every eligible historical-core task, with its assigned tool/reference grasp, run under the matched baseline and final controller. Add a predeclared balanced grasp/asset extension that covers all four grasps and every additional catalog tool across the broad object set. This need not be the full Cartesian product; provide its coverage matrix.
2. **Selection benchmark:** task records contain object/start/goal and allowed fixture context independently of tool choice. Evaluate the selection arms below across the complete broad task suite. Keep historical task-tool provenance, but do not let a historical assigned tool leak into the task-conditioned selector's inputs. Declare any deduplication by scene/goal before execution.

Project runtime before launching. Reduce optional repeats, diagnostic crossed matrices and secondary variants first if necessary; retain full-core baseline/final evaluation and broad tool/grasp selection as required work. If full completion proves impossible within 15 hours, keep the original denominators and explicit pending counts, with resumable commands. A subset must never be renamed “full evaluation.”

## 5. Build and validate the contact-closed teacher first

Use a finite-state skill with measured guards and bounded recovery:

```text
NAVIGATE → SEEK_TOOL_CONTACT → DRIVE_TO_SUPPORT → VERIFY_PIVOT
         → ROTATE_WITH_CONTACT → RELEASE → SETTLE → VERIFY_OUTCOME
                       ↘ RECOVER_CONTACT / REESTABLISH_SUPPORT ↗
                       ↘ ABORT_AND_REPLAN
```

For no-fixture cases, use a feasible table support edge or a validated lever/scoop skill; do not pretend a missing fixture exists. If the object can only slide from the current state, record that capability limit.

### Observations and mode estimation

Use object pose/velocity, tool/TCP pose, robot state, fixed `T_GT`, tool/object/fixture geometry, simulated contact pairs, points, normals and available normal forces. Document these as privileged simulator measurements and separate them from a future sensor implementation. Do not invent unavailable tangential forces.

Estimate sticking/sliding/pivoting using contact-point relative tangential velocity, support motion, object angular velocity, contact persistence and normal-force hysteresis. Track an object material point/contact patch and its corresponding fixture point over time; raw contact-manifold point jitter is not evidence of slip. Use smoothed measurements, dwell guards and confidence/unknown states.

### Executor behavior

1. Navigate using the existing IK walk and collision/sweep checks, preserving the corrected material-contact-point arc.
2. Search for tool contact within a bounded spatial/time envelope. Confirm the intended tool–object pair; distinguish gripper–object and tool–fixture contacts.
3. Drive toward the support until measured object–fixture contact persists. Permit temporary increases in final-goal error while the preparation stage makes progress toward its own contact subgoal.
4. Verify support geometry and a credible pivot before entering rotation. Reject a collision wall that cannot supply the required rotation direction or clearance.
5. Regulate contact normal force using a bounded admittance/normal-offset update. Verify the normal direction/sign; clip offset, velocity and integral windup. Select a conservative force band on development scenes, with mass/geometry-based scaling where justified. Do not bypass the independent safety reflex.
6. Advance the arc using **measured object angular progress**, with a bounded lead angle. When the object lags, hold/recover force and contact rather than advancing a time-indexed path away from it.
7. Detect support-edge translation, contact loss, blocked motion and excessive force. Pause rotation, back off if required, search locally for contact or reestablish support, and cap recovery attempts (initial default: two per skill). All attempts consume time.
8. Release only after crossing the relevant balance region or reaching a valid stable target basin; then measure the settled pose and dwell. Distinguish transient tilt, wrong-face settling and falling back.

Log state transitions, measured guard values, force setpoint/error, angular lag, patch slip, support drift, recovery attempts and termination reason. Skill thresholds belong in one frozen configuration, not in scattered tool-specific conditions.

### Teacher gate

Before large data collection, show repeated completed `establish support → rotate → release → settle` sequences on at least two eligible tool/object/support contexts and multiple development seeds. Save matched failures. If this fails, spend the allocated executor budget diagnosing contact geometry/IK/force direction; do not immediately collect millions of nearly identical failed ticks.

Keep a geometry-only teacher as an explicit baseline. If it outperforms learned ranking, report that honestly and diagnose which predictions remove good skills. The learned method must earn its improvement through paired tests.

## 6. Collision geometry and conditional scoop/lever skills

Inspect loaded collision shapes for thin-end tools and compare them with the mesh/visual model. Reuse existing CoACD decomposition where present; ensure the fixed-attachment implementation does not silently revert to one convex hull. Cache decomposition settings, mesh hashes, part count and physical properties.

Validate tip thickness, concavities, table clearance, initial penetration, contact-force stability and robot/gripper reach. Tool “thin end” and exposed length must be computed for each `T_GT`; a category name alone is insufficient. Use the same collision version in collection, training, scoring and evaluation.

Only enable scoop/lever if a physical probe can reach under/along an admissible object edge and generate the intended lift/pivot without penetration or state writes. Retain wedge/brace/rising skills for geometries where they are appropriate. A tool unable to scoop can still participate via other skills.

Geometry changes require recollection and matched-baseline reruns. If additional decomposition work is too slow or cannot pass the probe within its allocation, record the failed gate and keep that family disabled; still complete the frozen-grasp contact/graph/WM/selection pipeline. Do not claim a new non-convex capability merely from a flag or mesh screenshot.

## 7. Graph-guided, failure-boundary and on-policy collection

### 7.1 Graph representation

Adapt `graph213` instead of rebuilding an unrelated graph system. A context identifies tool geometry/version, fixed grasp, object geometry and fixture setup. Nodes retain canonical gravity/support-face cell, fixture gap relation and yaw, and add contact mode, settledness, pivot confidence and support-slip status. Store continuous geometry/contact descriptors alongside coarse keys for transfer and pruning.

Edges represent actually executed skills or primitive stages and contain source/destination, canonical action, execution parameters, grasp transform, contact sequence, charged ticks, force statistics, contact/pivot losses, recovery count, peak tilt, settled face change, final task-independent effect and replay provenance. Keep both successful and failed edges. A node key is an abstraction, not proof that all continuous states in the bin are interchangeable.

### 7.2 Reuse the demonstrated G0c policy

Begin with the Phase 2.14 common collector budget: up to 30 proposals, up to 20 feasible, K=8 executed/labelled branches from the same saved state. Tune size only after throughput measurement and apply identical budgets to collection controls.

G0c's local continuation score starts from:

```text
1/sqrt(1 + visits(node))
+ 0.5 * min(tipping_ease/3, 1)
+ 0.3 * indicator(fixture gap is near/touch)
- 0.5 * indicator(not settled)
```

Use the highest-scoring eligible current branch end with probability 0.8 and a random eligible end with probability 0.2. Verify the exact source behavior before adapting. First demonstrate a literal frozen-tool G0c port against uniform continuation; add boundary targeting as a separately named extension.

Do not conflate this with the older G0 branch-label ranking. For G0c, the baseline labelled set is uniform. For the Phase 3.5 boundary extension, a starting K=8 allocation is 3 uniform feasible branches, 3 teacher/boundary perturbations and 2 on-policy/recovery proposals, filling absent sources uniformly. Record each branch's source and sampling probability.

Gv is optional after G0c works. Estimate source-context usefulness statistics from training graphs only, shrink sparse classes toward the local rate, and condition transfer on geometric similarity. Compare a shuffled-statistics control on a matched diagnostic. Use local G0c as fallback on unsupported categories; do not assume historical in-category transfer generalizes.

### 7.3 Target failure boundaries, not failure repetition

Collect matched local variations around:

- High tool contact force with little object rotation.
- Tangential sliding versus retained tool–object contact.
- Support sliding versus stable pivoting.
- Immediately before and after object–fixture contact establishment.
- Partial tipping followed by fall-back versus stable face change.
- Contact loss followed by recovery versus unrecovered failure.
- Planner-visited states where all candidate scores predict little progress.

Vary contact location, approach direction, force target, arc lead, drive distance, release timing and support gap within valid geometry. Keep successful and failed outcomes from the same parent state together. Repeatedly test apparent successful transitions on fresh small perturbations to distinguish robust behavior from accidental impacts.

Use a bounded failure buffer with novelty, recency, recoverability and attempted-repair counts. Stop re-expanding unproductive states after a declared cap; prioritize boundaries where nearby actions exhibit different outcomes or the teacher has a viable recovery. Save precursor trajectories so hard states can be reached through execution.

Simulator branching/state restoration is allowed for **training data generation** and must be declared. Charge every branch, navigation, release and settle tick; report reset/restore counts and wall time. For collector comparisons, use the same reset privileges and initial snapshots. G0c local continuation avoids additional global archive jumps, but counterfactual branching itself still uses simulator state access. Final evaluation permits normal episode initialization only, no intermediate saved-state resets.

### 7.4 Collection arms and dataset integrity

Use a matched training-context diagnostic with:

- U: uniform branches and continuation, same teacher/skill vocabulary.
- G: G0c continuation with the same proposal pool and tick budget.
- GB: G0c plus failure-boundary/on-policy sampling.

Match total simulator ticks and report environment steps, skill counts, useful transitions per 1,000 ticks, unique nodes/edges, stable face changes, complete support-to-release sequences and repeatability. Compare model/downstream benefit on the same held-out data/tasks. If only U versus GB is affordable, attribute the effect to the whole collection package, not graph guidance alone.

Recollect broad ordinary manipulation as well as hard events. As an initial replay composition, use approximately 40% broad play, 40% transition/boundary practice and 20% on-policy controller trajectories; log actual proportions and keep a minimum broad-play share to protect yaw/position accuracy. This is a sampling starting point, not a proven optimum.

At least one on-policy refresh must use the new planner/teacher on training tasks, followed by a checkpoint update before final freeze. Checkpoint data incrementally. Do not train on full-evaluation tasks or retrospectively add their failures to the current reported model.

## 8. Learn short-horizon dynamics and skill outcomes

### 8.1 New world model W35

Reuse the established geometry-conditioned ensemble architecture where practical. Inputs: object pose/velocity, robot/tool state, fixed grasp geometry, object/tool point geometry, fixture geometry, action and declared contact-state observations. If category metadata is an explicit input, disclose it and handle unknown categories; geometry should support the shared cross-category model.

Predict object motion and available contact quantities/modes, with multi-step training evaluated on short free-running rollouts. Do not predict tool-in-gripper motion. If contact features are inputs, future features during imagined rollout must come from predictions/geometry, not future simulator observations. Provide a contact-input ablation if feasible.

Evaluate rotation/position error at several horizons, contact-event precision/recall, mode-transition calibration and within-state candidate ranking regret, stratified by ordinary sliding, approach, pivot onset, maintained rotation, contact loss/recovery and settled face change. Report free-running and teacher-forced errors separately. Fit capacity to data; do not spend the phase on unconstrained architecture sweeps.

### 8.2 Skill outcome model O35

Train a compact ensemble conditioned on state/geometry, fixed grasp, skill type/parameters, current contact mode and remaining budget. Predict:

```text
P(required contact-mode transition completes)
P(contact loss / pivot slip / target-object loss)
settled endpoint effect and goal-conditioned success probability
skill duration and probability of completing within remaining time
endpoint reachability/continuation feasibility where labeled
```

Use explicit `release → settle` labels. Model multimodal outcomes with event-conditioned heads/distributions rather than averaging “no tip” and “completed tip” into a fictitious halfway rotation. Hindsight goals may relabel achieved settled outcomes within training partitions; use failed goals too and never leak final test goals/outcomes.

For whole-episode prediction, train a distinct head/model `V35(z, c, remaining_budget, controller_version)` on complete on-policy training episodes. Its target is success under the declared controller, not success of an arbitrary first skill. Treat timeouts as censored for time-to-goal rather than assigning successful completion at the cap. If data are insufficient, report this and use a validated skill-chain score; do not call it calibrated episode success.

Include within-decision pairwise ranking loss if it helps held-out regret, with probability calibration checked on separate development data. All branches of one parent decision must share a split. Freeze normalization, calibration and weights before test scoring.

Physical Phase 3.4 episodes may guide diagnostic design or pretraining only with explicit domain labels and validation. Their acquisition/slip/drop outcomes must not be relabeled as frozen-grasp outcomes. New matched data are the primary supervision.

## 9. Planner: discrete contact sequence and local WM control

### 9.1 Skill graph search

Use the learned graph as a proposal/reachability prior. Search two macro stages by default: establish useful support/contact, then rotate and release. Permit a bounded third stage for an intermediate stable face if necessary. Re-evaluate every retrieved edge under current continuous geometry, grasp, IK and contact conditions; observed edges from another context are hypotheses until instantiated and checked.

Start with beam width 4 and horizon 2 macro skills; bound generated/scored candidates and report latency. Use O35 for edge success, mode transition, failure and duration scores; use W35 for short local motion feasibility and proposal scoring. Do not treat a product of edge probabilities as calibrated chain success without validation: contact outcomes are dependent.

Preparation is scored against its mode/subgoal plus terminal continuation value, allowing temporary worsening of final pose error. After every executed stage, verify the measured mode and replan from the actual state. Abort/recover when an expected contact transition fails; never continue a cached chain blindly.

### 9.2 Local MPC and execution consistency

Keep the established arc correction, rising/twist candidates, IK walk, turn-during-travel, least-turn roll, travel-time cost, fixture sweep checks, memory/tabu, bounded retries, median force reflex and stable-goal hold where compatible. Add certified blocker/wedge and conditional scoop/lever proposals with protected family slots.

Use a measured-rotation/contact-state feedback executor for the chosen skill. Scoring must represent that executor: simulate its feedback law in model state or use skill outcomes trained from the same executor. Replaying an unrelated open-loop command sequence is only a diagnostic approximation and must be labeled.

Start with about 24 finely scored local candidates. If adding value pre-ranking, preserve a uniform floor and minimum slots for new contact-transition families; log generated → geometric → IK → pre-ranked → WM-scored → executed → successful-mode counts. Do not increase search width without showing useful candidate support.

Choose a small set of ranking variants on development data: outcome-only, WM-only, and an outcome/WM combination. Mean ensemble ranking with an explicit safety constraint is a candidate for face goals; compare against inherited CVaR rather than assuming either is best. The “strongest” final pipeline is the best verified current-setting combination, not all historical switches enabled simultaneously.

## 10. Tool and grasp selection on the broad suite

For task `z`, select `c=(tool instance/category, fixed T_GT)`; optionally select a fixture from a declared external-setup catalog as a secondary experiment. In the primary with/without-fixture comparison the fixture context is supplied and identical across selectors. This isolates tool/grasp selection from fixture relocation.

Required arms, same task starts/goals and frozen inner controller:

| Arm | Selection rule |
|---|---|
| Universal fixed | One tool/grasp selected on development tasks |
| Category/object fixed | One configuration per declared category/object, development-only |
| Random feasible | Seeded random tool then grasp from admissible catalog |
| Geometry | Reach/exposed working-part/support-clearance rule, no outcome labels |
| Learned T | Select tool, fixed reference grasp per tool |
| Learned G | Fixed reference tool, select grasp |
| Learned TG | Joint tool and grasp selection using O35/V35 + W35 checks |

Retain the fixed configuration in restricted and joint candidate sets when admissible. Use deterministic geometry-only fallback rules and count failed selection/reachability as end-to-end failures. Do not silently discard a task when the selected tool is unreachable.

Expose the broad catalog, targeting 50 tool instances with four poses where available. Use a common total inference budget per task for practical selection: geometry screening, balanced coverage across tools, then outcome ranking and short WM checks on a shortlist. Log all pruning stages and selected coverage. Add an exhaustive small crossed diagnostic to measure shortlist regret and selection opportunity; this is a privileged analysis, not the deployed selector.

Use globally comparable scores: orientation/position in tolerance units, duration in budget units, calibrated failure probabilities and a fixed development-selected uncertainty penalty. Never compare separately z-scored action-pool costs between configurations. When comparing tools, include their actual preparation and recovery costs. Acquisition/retention penalties are absent by design.

On the full broad task suite, prioritize universal fixed, random feasible, geometry, Learned T/G/TG and category-fixed arms as budgeted at the first runtime gate. Runs of identical `(task, configuration, controller, seed)` may be shared between selectors, but preserve paired statistical dependence. Score and freeze selections before reading their evaluation outcomes.

Measure success gains, within-task ranking AUC/regret, calibration, configuration diversity, candidate support, compute time and whether configuration effects repeat on fresh seeds. Report actual evaluated tool/category/grasp coverage; having many catalog entries alone is not large-scale execution evidence. Include a repeated-seed crossed subset to distinguish stable configuration effects from luck.

## 11. Comparisons, ablations, and claims

Primary controller contrast: final Phase 3.5 versus a matched legacy frozen-grasp controller on the entire eligible broad historical core. Primary selection contrast: learned TG versus the development-chosen universal fixed configuration under the same Phase 3.5 inner controller on the broad selection suite. Predeclare these two hypotheses and a multiplicity procedure, such as Holm correction.

Run these decomposition comparisons on a predeclared representative subset if a full matrix is too expensive:

| Component | Matched comparison |
|---|---|
| Contact feedback | Same skill/geometry with open-loop versus feedback executor |
| Graph/boundary data | Same architecture/training budget on U versus G/GB data |
| Learned models | Geometry teacher, WM-only, outcome-only, combined |
| Skill sequence | One-stage greedy versus two-stage mode planning |
| Geometry change, if any | Same controller on hull versus validated decomposition |
| Historical bridge | Re-run a1 under frozen attachment and common collision model |

Do not subtract old physical-grasp rates from new frozen-grasp rates and attribute the difference to the planner. Tool retention is guaranteed here; disclose the simplification prominently.

Report numerator/denominator, paired differences, intervals clustered by task/context, and paired discordant counts/tests. Keep reorientation-face, reorientation-yaw, reposition, repose-face and repose-yaw separate, plus no-fixture/fixture, tool category, grasp family and object shape/category. Report initialization-invalid counts separately with fixed rules; include controller-caused collision, timeout, contact loss and object loss as failures.

Mechanism metrics must connect the claimed improvement to behavior: contact dwell, pivot slip distance, force-band adherence, completed support establishment, settled face changes, falling-back rate, recovery success and time spent in each stage. Log all denominators; conditional success after reaching a pivot is not end-to-end success.

## 12. Fifteen-hour execution schedule and decision gates

Stages may overlap through guarded jobs. Reserve evaluation capacity early and recompute the queue forecast from measured runtimes. The deadline includes reporting and videos.

| Elapsed time | Required milestone |
|---|---|
| 0:00–0:45 | Audit sources/resources; freeze catalog/splits/manifests; implement rigid attachment adapter; inventory maximum benchmark; measure baseline throughput; write resume commands |
| 0:45–3:00 | Contact-state estimator and teacher/executor; collision audit/probes; complete or queue all 288 smoke cells for matched comparison; start broad baseline evaluation |
| 3:00–5:30 | Teacher gate; U/G/GB collection and failure-boundary practice; first W35/O35 training while collection continues |
| 5:30–7:30 | Bounded skill-graph planner; model/ranking tests; one on-policy refresh and checkpoint update; development selection matrix and calibration |
| 7:30–8:00 | Freeze final controller/models/catalog/selection rules; launch all remaining full-core and broad selection jobs; freeze video-selection rules |
| 8:00–13:00 | Complete full evaluation and predeclared ablations/replicates; stream analysis and render verified counted rollouts concurrently |
| 13:00–15:00 | Finish primary jobs, statistical analysis, native-resolution mosaics, local webpage and QA; final method/report/failures/handoff |

At hour 0:45 estimate `episodes × measured seconds / safe workers`, plus selection, training and rendering cost. Count unique executions after safe result reuse. Reserve enough CPU/GPU/RAM for the full required core. If the forecast is infeasible, immediately reduce optional breadth of **experiments** (additional variants/repeats), not silently the required benchmark, and record the projection.

At hour 3, if non-convex scoop work has not passed its physics gate, defer that skill family and focus on blocker-assisted tipping. At hour 5:30, if teacher outcomes lack useful transitions, diagnose the action/contact feasibility rather than adding WM capacity. At hour 8 freeze the best verified method; do not keep tuning while consuming the full-evaluation window.

After freeze, fix only correctness issues with a versioned amendment and matched reruns. Never select a new checkpoint from final test success. If a primary queue remains incomplete at the deadline, report verified complete/remaining counts and a resume command; never manufacture completion or claim the numerical target was achieved.

## 13. Engineering checks and resumability

Before trusting collection/evaluation, verify:

- `T_GT` invariance under load; correct tool collision geometry; no target pose writes during execution.
- `arc_tip` frame math and material point tracking for all four grasp transforms.
- Contact-pair identity, force sign/units, relative velocity and hysteresis at mode boundaries.
- Feedback stops advancing rotation when the object stalls and actually reacquires contact in a controlled loss test.
- Branch restore determinism, equivalent starting states and charged-tick accounting.
- Graph keys/statistics are context-aware; test scenes/graphs never enter training lookup tables.
- Dataset parent groups do not cross splits; future contact inputs/termination labels do not leak into predictions.
- Selector uses comparable scores and no unexecuted test outcomes; identical configuration records are reused consistently.
- Success requires settled measured pose, including release; transient tip and wrong-face settling remain failures.

Use the repository's guarded queue/resource controls. Snapshot code/configuration for each run. Save results atomically per scene/episode, checkpoint model/optimizer/RNG/data manifests, and validate restart behavior with a bounded interrupted test before long jobs. Resume from valid saved outputs, not merely queue status. Store durable outputs on disk outside `/tmp`.

Update `METHOD_35.md`, `RESULTS_35.md`, `RUN_LOG_35.md` and `HANDOFF_35.md` at least hourly, with measured counts and precise current status. Record decisions and rejected variants with evidence. Keep a job ledger with commands, resources, hashes, seeds, status and resume paths.

## 14. Artifact, video and final deliverables

Use a clear robotics research narrative: question, fixed-attachment assumptions, pipeline, broad paired results, mechanism evidence, tool/grasp selection, transfer, failures and reproduction. Generate tables/figures from immutable records.

Required outputs:

```text
docs/cross_effector_wm_3_5/
  CLAUDE_INSTRUCTIONS_35.md       # this assignment
  PLAN_35.md                     # frozen hypotheses, budgets and protocol
  CATALOG_35.json                # tools, categories, transforms, geometry provenance
  SPLITS_35.json
  MANIFEST_35_smoke.json
  MANIFEST_35_dev.json
  MANIFEST_35_full.json           # source mappings, exclusions and expected denominators
  MANIFEST_35_selection.json
  CONTROLLERS_35.json
  METHOD_35.md
  RESULTS_35.md
  REPORT_35.md
  FAILURES_35.md
  RUN_LOG_35.md
  HANDOFF_35.md
results/phase_3_5/{play,graphs,models,eval,scores,analysis,videos,artifact}/
scripts/v35/
interesting_results/305/          # copies of page videos and full-resolution panels
```

Provide a **3×3 main-results mosaic**, with six training/ID panels and three honestly held-out panels when supported by the split. Mix task types within panels to avoid blanks; use distinct counted episodes. Follow the standing two-thirds successes then one-third failures curation, reporting any shortage honestly. Do not repeat episodes to fill cells. Include a paired baseline-versus-ours video and selection comparisons on identical object/start/goal tasks.

Also show graph-guided play versus uniform, a complete contact-mode sequence, matched pivot-slip/contact-loss failure and recovery, and W35 prediction versus simulated execution. Provide clean and contact-annotated styles, both tool–object and fixture–object simulated-force channels (`N/A` without fixture), and clear fixed-grasp labels.

Reuse existing rendering infrastructure. Every video must have correct current/goal sidebar, appropriate native-scene goal markers/ghosts, 1.0× simulation speed, synchronized terminal holds and white separators, readable native resolution and high-quality encoding. No hand-staged result may be presented as evaluation evidence. Verify replay outcomes against original logs. Run automated and sampled visual QA before calling the artifact complete.

Build the local webpage and publication-ready asset bundle. Use an already authorized publication route if available; otherwise deliver the local artifact and exact publishing instructions without claiming it is live.

The final report must answer:

1. Did the new executor maintain contact and complete stable face changes more reliably?
2. Did graph/boundary collection improve useful transition coverage and downstream control at matched cost?
3. Did outcome learning and contact-mode planning add value beyond the teacher and WM-only baseline?
4. Did tool/grasp selection outperform a fixed configuration on the broad suite, and which categories/grasps were actually exercised?
5. Which geometry-dependent skills were demonstrated, which failed their gate, and what limitations remain?
6. How many trials/tools/objects/categories/grasps were planned, completed, invalid, failed or pending?
7. What is the exact command to reproduce each result and resume any unfinished required work?

Finish with the measured outcome and remaining bottleneck. Fixed attachment removes grasp instability from this phase; any improved success must still be decomposed into attachment assumptions, collision representation, contact execution, data, planning and selection through the matched experiments above.
