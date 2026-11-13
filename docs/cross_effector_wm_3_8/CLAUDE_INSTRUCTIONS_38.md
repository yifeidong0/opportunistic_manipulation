# Phase 3.8 — Geometry-Conditioned Hierarchical Dynamics and Diverse Contact Exploration

Status: execution specification; no Phase 3.8 experiments have been run by writing this file. Date: 2026-11-12.

Read [repository guidance](../../CLAUDE.md), [Phase 3.7 actual method](../cross_effector_wm_3_7/METHOD_37.md), its results/failures and source, and the [bilingual methodology](METHODOLOGY_AND_VALIDATION_38.md). Follow this document to implement, recollect, train, diagnose, improve, evaluate, and produce the artifact. Preserve historical runs and source snapshots.

## 0. User mandate and persistence

The user requests a substantial methodological repair and sustained research effort. There is **no fixed upper time budget**. Execute **at least 20 hours of meaningful active work**, then continue evidence-driven improvement toward a clearly better hierarchical controller. Twenty hours is a minimum effort allocation, not a deadline or a guarantee of success. Do not close the phase after an early negative pilot as in Phase 3.7. Do not count laptop suspension, idle waiting, concurrent workers summed together, or deliberately slow rendering as the minimum active effort. Track elapsed wall time, active orchestration/experiment time, CPU-worker hours, GPU-hours, and suspension separately.

Run the complete chain first on a representative **one-third benchmark**, including newly collected data and retrained L1/L2; expand to the complete benchmark after development gates pass. Iteratively inspect failures, formulate a falsifiable explanation, change a bounded mechanism, and run paired tests. A failed gate returns to development; it does not end the phase. Repeated null results require a different hypothesis, representation, controller, or data acquisition experiment rather than more identical trials.

The performance objective is a substantial improvement over both the strongest applicable historical controller and a strong matched short-horizon controller without L2. An achieved objective must include statistical evidence, important ablations, complete denominators, artifact QA, and at least 20 active hours. If an external limit interrupts work, leave it resumable and explicitly incomplete. A user stop always takes precedence. Never manufacture improvement, selectively delete failures, or repeatedly tune against the same locked test set to meet this objective.

### Coding-model fallback requested by the user

Continue with the assigned coding model, referred to by the user as **Fable**. If its quota is exhausted, switch to **Opus at the highest supported reasoning effort, preferably xhigh**, using the current Claude runtime's supported model/fallback configuration. This fallback is explicitly authorized; do not ask the user again for the same preference. At startup inspect the installed runtime's help/configuration and available model identifiers, and prepare a concrete supported fallback or launcher/handoff before starting long work. Do not invent a model alias or claim that `xhigh` exists if the runtime does not offer it. Record the actual model and effort before/after switching; preserve experiment state and source version. Do not change accounts, purchase capacity, expose credentials, or configure unrelated services. If switching cannot be automated through available interfaces, checkpoint the work and state the exact runtime limitation and resume action. A Markdown instruction alone cannot change a running service's model or continue computation on a sleeping laptop.

## 1. Scientific objective and inherited constraints

Build a shared, goal-agnostic physical world model at two temporal scales, aligned with two exploration graphs and hierarchical MPC. The hierarchy must help choose and execute useful preparation followed by contact-mode transitions, particularly stable face changes.

```text
Diverse physically valid roots + reached-state archive
                        ↓
Fine-state graph ← executed trajectories → contact-primitive graph
       ↑                   ↓                        ↑
 targeted resets     SAME executor data       model-error diagnostics
                        ↓
 Tool/object/fixture geometry encoders + local contact geometry
                        ↓
      L1: tick dynamics       L2: closed-loop primitive dynamics
                        ↓
 Contact-graph sequence search → L1 first-primitive refinement
                        ↓
 Contact acquisition → verified pivot → release/settle → replan
```

- No learned object/tool/fixture identity embedding in OURS, L1 or L2. Filenames/IDs may index geometric assets and provenance, but no identity/category code enters a learned dynamics network. Primitive-type and physical body-role tokens are allowed. Category information can restrict a category-specific selection baseline, not supply hidden dynamics labels.
- Selected tool attachment `T_GT` is rigid during an episode; candidates and episodes may use different grasps. Reaching a tool pose at reset requires a compatible robot configuration. Do not reposition a rigid tool independently of its gripper.
- Evaluate with zero or one fixture, top height in [0, 10] mm; zero means no actor. Preserve the geometric exclusion of thin lying-to-upright goals and count exclusions. Training roots may be unstable or edge-supported, but do not introduce prohibited evaluation goals to inflate capability.
- Tasks: face-changing reorientation, yaw reorientation, repositioning, and repose. Repose starts by resolving orientation/support requirements, then refines yaw and position. Keep geometric tolerances and measured stable-dwell success comparable across methods.
- Task goals enter planning costs, not learned task-success/reward/value heads. Predict physical state, modes, time, and physical termination events. Contact/abort event prediction is permitted.
- Current pose/contact observations are simulator measurements. Label contact forces as simulated; this is not a real tactile-sensing result. Keep sensing/physics access matched across primary comparators.
- Retain validated kinematic pre-filtering, full-tool fixture sweeps, navigation budgets, orientation staging, and physical workspace risk, but expose each mechanism for controlled comparison.

## 2. Lessons from Phase 3.7: implementation acceptance requirements

Historical reference numbers are evidence to audit, not new results: ours36 succeeded on 133/288 smoke trials; contact-feedback-only 120, flat depth-2 122, macro MLP 123, macro diffusion 123. Macro prediction remained close to the no-motion baseline. Use raw records rather than stale prose to reproduce comparisons.

| Observed limitation | Required Phase 3.8 repair | Acceptance evidence |
|---|---|---|
| L2 used object/tool ID embeddings | Explicit geometry-conditioned L1 and L2 | Identity renaming leaves predictions unchanged; unseen geometry passes through the same interface |
| L2 trained on old executor, deployment modified actions | One versioned primitive/executor contract in collection and MPC | Matching controller/config hashes on training segments and deployed model |
| L1 diagnostic consumed recorded future actions | Online-feasible L1 comparator; recorded-action rollout separate | No realized future action in primary inference inputs |
| First 8 recorded actions called planned actions | Generate proposed actions from state/primitive before execution | Dataset provenance and inference-equivalence test |
| Imagined next state copied old joints/contact tokens | Consistent robot/contact/support update and uncertainty propagation | Two-primitive composition and reachability checks |
| L1 top-six shortlist excluded preparation | Macro-route coverage before short-horizon ranking | Trace showing a preparation action retained despite poor immediate goal progress |
| Contact feedback mostly slowed motion | Force/contact/rotation feedback around a verified pivot | Force, slip, pivot, progress, release and settle traces |
| Macro graph largely descriptive | The graph actually supplies transition hypotheses and search constraints | Search trace, graph-off ablation, node-to-trajectory correspondence |
| Diffusion uncertainty/risk differed from MLP | Same risk semantics and outputs; distinguish epistemic vs predictive spread | Predictor interface tests and matched score audit |
| Global resets mainly settled; contact repeatedly rebuilt | Diverse roots, validated transient resets, and local continuation | Contact-establishment overhead and transition yield per charged tick |

Inspect `scripts/v37/{seg37,macro37,play37dg}.py`, `src/opportunistic_play/planning/{mpc37,contact_executor}.py`, and the actual earlier graph collectors. Verify discrepancies before carrying code forward. Preserve old implementations as historical baselines. Do not conclude that hierarchy or macro prediction is fundamentally impossible from the previous adapter's failure.

## 3. Benchmark design: one-third first, then full breadth

Inventory the largest valid existing tool–grasp–object–fixture/task manifest. The prior reference is about 47 tool instances, 170 grasp configurations, and 36 target instances, not category counts. Audit geometry, available grasps, valid fixtures, task distributions, and exact current counts.

Define `FULL38` before controller tuning. Construct `SMOKE38_DEV` as approximately **one-third of its trial/configuration contexts**, stratified across tool geometry, object categories/instances, grasp poses, fixture presence/type/height, support faces, and task difficulty. If a repaired manifest remains 1,029 trials, a third is 343, but compute from the actual valid manifest. Do not independently take one-third of tools, objects, and fixtures: that would shrink their Cartesian product to about one twenty-seventh. Include broad marginal coverage and publish counts by every axis.

Create disjoint training-play contexts, development probe roots, and locked test roots/tasks. Historical tasks already used for design are development/previously evaluated. The remaining two-thirds must contain fresh starts/goals for confirmatory evaluation; mark which geometries were seen during training versus held out by grasp, instance, category, or combination. A held-out context is not automatically an unseen object/tool. All branches from the same root and geometrically equivalent duplicate roots stay in the same split across collectors and files.

The small initial implementation probe can have 24–48 paired cases, but it is not the requested one-third smoke. Finish the actual one-third suite, new data collection, model training, and decisive ablations before expanding. When adding training contexts for full-scale coverage, keep test instances/roots protected and compare retrained baselines on the same new data. Report both the complete manifest and the untouched two-thirds separately; do not call the development third untouched.

Keep all evaluation starts ordinary, physically valid task starts. Use privileged edge-balanced or fixture-adjacent starts in separately labeled primitive diagnostics, not as substitutes for full approach-to-goal task evaluation.

## 4. Primitive repertoire: table pivot or step pivot is a planning decision

A primitive is a parameterized closed-loop physical operation with entry checks, controller state, physical setpoints, duration limit, event termination, and recovery. Primitive IDs describe operations, never object names or desired benchmark outcomes. Use one common executor library in play, learned prediction, and online control.

### 4.1 Core operations

| Primitive | Physical purpose | Mandatory checks/feedback |
|---|---|---|
| Approach/acquire | Reach a selected tool–object contact patch | Swept geometry, IK, intended contact pair, bounded acquisition |
| Translate/seat against step | Establish object lower-side/bottom-edge contact with the low step | Object–fixture contact location, reaction, relative slip; no tool–fixture jam |
| Direct table pivot | Rotate about an admissible object–table support edge | Support edge motion, lever arm, object rotation, force/velocity limits |
| High-edge push with step support | Push the upper edge/upper side while the opposite lower edge is blocked by the step | Correct moment direction, actual step support, sliding/climbing/jamming detection |
| Side/bottom poke | Apply a localized push to initiate rotation about table or step support | Geometry-selected contact height/direction; distinguish pivot from translation |
| Scoop/wedge/lever insertion | Enter an existing admissible opening and create a supporting/lifting contact | Thin/non-convex collision fidelity, real clearance, insertion gate, reaction force |
| Recontact/reposition | Restore a lost useful contact with bounded effort | Preserve reachable continuation; no repeated identical retries |
| Controlled release/settle | Remove tool contact without undoing the rotation | Object stability, support identification, residual velocity and dwell |
| Yaw/position refinement | Complete residual repose error after support changes | Maintain achieved support/orientation; recover stage if disturbed |

### 4.2 User's high-edge/low-step pivot: primary skill to implement

For a geometry-selected candidate pivot direction, bring the object's lower edge on the opposite side of the applied push into contact with the step. Contact the upper edge/upper side with a suitable tool patch, then apply a wrench tending to rotate the object about the supported lower edge. Use the instantaneous contact geometry to compute/check the sign of the moment about the candidate axis, `tau_axis = axis · ((p_contact - p_pivot) × F)`, alongside gravity and measured motion. Do not assume that a high push always causes tipping or that every 10-mm step supplies a fixed pivot.

Track whether the lower edge sticks, slides along the step, climbs over it, or loses contact. Advance the contact trajectory according to actual object rotation and support geometry, not an unobserved fixed arc. Adapt normal preload within force limits; if rotation stalls, diagnose whether to change contact height/direction or reseat support. Blindly reducing tangential speed whenever tilt appears is not the intended controller. Identify the post-critical rotation region and release so the object settles onto the desired support face instead of being overdriven.

Maintain separately timed approach, seating, pivot, recovery, and settle phases. A candidate switch does not reset consumed navigation/recovery budgets. Infeasible contact configurations return to planning promptly. Tool retention is guaranteed by the attachment model; target-object slip remains an important failure.

### 4.3 Geometry integrity for bottom interactions

Audit visual mesh, collision mesh, convex decomposition, contact offsets, thin-tip thickness, and point-cloud sampling together. Preserve functional recesses and thin edges where the simulator supports them. Do not use a convex hull that fills a scoop's usable space and then claim to test scooping. Reject impossible insertion under a flush object; do not create a gap by teleporting it, disabling collision, or changing contact offsets/materials to force success. An initial side poke or partial tilt may legitimately create an opening for a subsequent scoop.

A collision-geometry correction is a benchmark change: pin its version and rerun relevant baselines on that same version. Compare old historical numbers only with the change disclosed. Validate the corrected geometry in contact probes before broad collection.

### 4.4 Planner responsibility

Generate multiple physically plausible route families: direct table pivot; seat against step then high-edge pivot; poke/tilt then insert and pivot where feasible; direct slide/yaw for applicable goals. Let predicted physical outcomes, feasibility, risk, and time decide between routes. Do not force every face-change task through a fixture. For repose, solve orientation/support first, then residual yaw/position with hysteresis. Keep this staging identical in hierarchy and matched flat baselines unless explicitly ablated.

## 5. Diverse roots, transient resets, and graph expansion

The user explicitly authorizes simulator initialization of interesting object/tool configurations for data collection. Exploit this substantially while distinguishing initialization from executed transitions.

### 5.1 Root library

Create a versioned geometry-generated root library spanning:

- normal starts with tools far from and close to the object;
- different stable support faces, yaw angles, tool contact patches and grasp orientations;
- object at varied distances/orientations relative to a step, including just before and just after lower-edge contact;
- high tool contact with opposing lower support against a step;
- direct table-edge pivots and partial rotations;
- object balancing near an edge with compatible tool support;
- unstable configurations close to falling forward/backward, with small velocity/preload variations;
- contact-loss, slipping, jammed, and recovery neighborhoods;
- feasible insertion entrances and partially inserted contacts where supported by geometry.

A root generator must use geometry and physical constraints, not benchmark-specific names. Sample boundaries and continuous neighborhoods, not only a small bank of canonical successful poses. Log root-family proportions, acceptance/rejection reasons, contact layout, stability, and physical parameter variations. Keep nominal benchmark physics fixed for primary comparison; any friction/mass perturbation experiment uses a predeclared distribution common to all arms.

Construct robot joint state through IK/collision checks with the rigid attachment. Validate penetration tolerances, contacts, velocities, force spikes, and energy consistency. For unstable roots, do not demand static settling and thereby erase the intended state: use short validation that accepts plausible motion and records the actual post-validation state. Snapshot at that measured boundary. Do not maintain balance with a hidden constraint after rollout starts. Reject explosive or irreproducible roots; a physically plausible fall is a valid observed outcome.

### 5.2 Root provenance and reachability

Mark each root as `ordinary`, `synthetically_initialized`, or `reached_by_execution`. Store the generating procedure, validation cost, physics/config hash, executor state, random seed, parent root, and snapshot version. Restoring a state adds no physical edge. Never add an artificial edge from a normal start to a synthetic root.

Synthetic roots can teach local transitions before the planner can reach them, but full-task planning must discover valid paths from ordinary starts. Maintain reachability evidence and a synthetic-only flag. Periodically collect bridging trajectories from ordinary starts toward useful synthetic-root neighborhoods; do not assume reversible dynamics or reverse a recorded trajectory as a feasible action. Report local primitive competence separately from end-to-end success.

### 5.3 Two linked graphs, one trajectory store

`G_dyn` indexes actual state/history, context-compatible snapshots, contact geometry, visit counts, restore validity, and executed tick/chunk edges. `G_prim` abstracts support/contact configurations and connects them through complete primitive segments, indexed by primitive family/parameters and executor version. Each macro edge resolves to its tick path; each macro gap retrieves fine-state neighborhoods from which to collect.

Use geometric support/contact descriptors across objects, with local continuous attributes to prevent merging incompatible pivots. Keep observed, model-predicted, attempted-failed, and synthetic-root-only relations distinct. Learned transition distributions supply predicted edges. The graph is not a catalogue of task-success labels. Audit that exploration and MPC consume the same abstraction/schema rather than separate similarly named maps.

### 5.4 Adaptive collection rounds

Begin with broad roots plus geometry-based, goal-free primitive proposals, then alternate collection and model updates. An initial proposal for collection allocation is 25% diverse new roots, 25% local branch continuation, 25% compatible global archive resets, and 25% model-error/uncertain-transition neighborhoods. Freeze the pilot mixture and log every subsequent development revision. Within each bucket cover primitive families, support faces, geometry pairs, contact boundaries, and successes/failures.

At a selected root/node, execute multiple feasible parameter variants from the same snapshot. Retain every branch. Perturb around useful transitions to produce matched success, stall, slip, and contact-loss outcomes. Use both current-child continuation and resets to older nodes. A nonzero local-continuation budget preserves contacts that would be expensive to rebuild. More than one child may remain active in the frontier.

Rank collection opportunities by a recorded combination of coverage deficit, **validated prediction/ranking error**, reducible ensemble uncertainty, physical transition feasibility, and on-policy visitation. Few outgoing edges alone is insufficient: bound repeated attempts at traps and report unreachable-versus-underexplored ambiguity. Do not overweight noisy, inevitably lost states. Keep broad random sampling to prevent collapse.

After each round, train on actual observations and probe whether new data improves rare-transition prediction, same-candidate ranking, and control. Evaluate learning curves by charged simulator ticks and independent roots. Reserve substantial effort for collection and inspection: target at least roughly 40% of experiment resources across acquisition, trajectory QA, and targeted recollection over the phase, with actual CPU/GPU costs reported. Do not force percentages if a correctness issue needs repair, but do not reduce diversity to a short pilot followed by repeated training on the same archive.

### 5.5 Fair collector experiments

Compare independently:

1. Ordinary roots + uniform continuation.
2. Diverse roots + uniform continuation: root diversity effect.
3. Diverse roots + historical local graph continuation.
4. Diverse roots + fine-graph global reset.
5. Diverse roots + coupled macro/fine guidance: full proposed collector.

Hold proposer/executor, feasible-root distribution where applicable, branch count, physics, and charged action budget fixed for reset/guidance comparisons. A root-diversity contrast intentionally changes the root distribution and must be labeled so. Charge branch, recovery, settle, validation and root-generation simulation steps, report reset overhead separately, and include wall-clock comparisons. Do not grant only OURS teacher demonstrations or a better primitive library.

Validate transient restoration independently; restrict unusable root families honestly until repaired. Persist ancestry through all collectors, including the new DG arm. Split by ancestor and near-duplicate root families before normalization/training, not by output filename.

## 6. Geometry-conditioned L1 and L2: recollect and retrain

### 6.1 Geometry encoder contract

Encode explicit surface geometry for **object, mounted tool/gripper, and fixture** with PointNet-style permutation-invariant encoders or a justified local-point equivalent. Start from audited reusable geometry code in `wm28.py`/`wm31.py`; document which encoders are actually used rather than describing every historical feature as PointNet. Give L1 and L2 the same physical geometry information. Share encoders initially where useful, but an ensemble must retain enough independent capacity/bootstrap variation to express model disagreement.

Use surface points, normals, body-role masks, metric scale, and relative poses in consistent frames. Represent fixture absence with a mask; do not conflate it with an ordinary zero cloud. Preserve absolute dimensions and relative height: independent unit-sphere normalization without scale removes the very information needed for low-step pivoting.

Global shape alone may miss the active contact. Include local tool–object, object–table, and object–fixture patches; signed/nearest distances, normals, support edge/plane, contact height, lever arm, and relative velocity. Encode action/contact locations relative to the relevant geometry. Handle non-convex functional geometry consistently with collision models. Robot geometry/joint limits remain part of feasibility.

IDs may retrieve deterministic point clouds; they must not become learned categorical conditioning or asset-specific controller branches. Test asset renaming, point-order permutation, valid rigid frame transformations, and novel asset loading. Add geometry ablations: ID-based legacy L2 only as a named control, global geometry without local patches, and masked/shuffled geometry as a diagnostic. Never promote the ID ablation as OURS.

### 6.2 Observable state and primitive definition

Use object/tool pose and velocity, robot joints and needed velocities, physical contact history/normal/force/slip summaries, support geometry, fixture state, and executor phase/integrator state. Specify units, frames, quaternion order, sensor assumptions, and masks. History is useful for hysteresis/contact ambiguity; compare with a matched history-free model only as an ablation.

Primitive `u` comprises family, geometric contact target, direction/arc/force or impedance parameters, timing limits, termination rule, and executor version. Both family and parameters must be known before execution. Generate any planned action-prefix features from this contract before stepping physics; future realized feedback commands are training targets/logs, not inference inputs.

Train L1 on ticks and L2 on **new trajectories from this exact executor**. Historical data may be a separately declared pretraining pool when geometry/physics/controller contracts match; the main result must use newly collected Phase 3.8 data. Recollect or explicitly version-condition when a controller changes, and run a matched-data ablation of any history reuse. Do not silently pool incompatible executors under one label.

### 6.3 L1 physical dynamics

Predict next observable physical state and useful contact quantities from state/history, geometry, and actual tick command. Train one-step and validated short free-running losses. Because attachment is rigid, keep `T_GT` fixed by construction and remove the unnecessary in-gripper slip head/objective. Preserve target–tool and target–support slip prediction/measurement. Preserve no-motion samples and prevent rare-contact oversampling from destroying ordinary dynamics.

### 6.4 L2 physical macro dynamics

Predict a distribution over event/milestone states, terminal physical state, duration, physical termination, and contact/support transition under `u`. Stable-release endpoints and active-contact handoff endpoints are distinct types. Do not require all macros to end at rest: this would destroy continuous contact chains. Model endpoint type and timing explicitly; mask censored/interrupted records.

The endpoint must be sufficient for the next operation. Options include jointly predicting robot joints and TCP with forward-kinematics consistency, or predicting TCP plus a checked IK reconstruction under the correct branch/limits. Record reconstruction failures and their scoring. Predict contact/support state or recompute it from consistent predicted geometry with uncertainty; do not copy old contact tokens. Predict relevant velocities/controller phase unless a verified settled-reset contract justifies zero/reset values. Reject contradictory endpoint states rather than feeding them to the next model.

Use physical supervision on observed segment endpoints/milestones, valid rotation losses, contact transitions, and duration. Add cross-scale consistency only for the same controller rollout/known commands and time interval. Do not force L2 to imitate a biased L1 rollout. No benchmark-success, task-reward, or terminal-value learning is needed.

### 6.5 Uncertainty and architecture

Primary model: probabilistic ensemble MLP heads with geometry encoders, independent root-level bootstraps and seeds. Separate between-member mean variation from within-member predictive spread. Calibrate on held-out development roots, especially pivot/slip and unstable states. Track correlation with actual error, interval coverage, and ranking regret; uncertainty is useful only if it changes decisions or collection beneficially.

After the representation/executor contract learns useful transitions, compare a conditional diffusion macro predictor using identical geometry/history/action information, training data, risk outputs, and candidate sets. If using one diffusion network, label its samples predictive diversity, not epistemic uncertainty; use independent models for a true between-model proxy. Audit that risk/event heads exist for both families and are included identically. A missing head must not silently become zero risk.

Propagate multimodal physical hypotheses through macro composition. Do not reduce left/right tipping or different support faces to one mean state before the second step. Keep consistent ensemble identity/particle ancestry where appropriate. Calibrate or bound tail-risk estimation with the actual sample count. Report equal-candidate and equal-latency comparisons, parameters, tuning budgets, GPU time, and planning latency. Diffusion is a comparator, not a required winner.

## 7. Hierarchical MPC that can choose preparation

### 7.1 High level: contact-mode route search

Use `G_prim` and current geometry to propose admissible routes and uncertain transition hypotheses. Start with depth 2; extend to 3–4 when composition error/latency justify it. Empirical graph edges are priors, not an exhaustive list: permit learned proposals in unseen contexts, but label their uncertainty and enforce physical feasibility.

Allocate proposals across direct-table, step-assisted, insertion/lever if feasible, recovery, and refinement routes **before** any L1 shortlist. Preserve a minimum quota for preparation actions whose immediate error is unfavorable. Score terminal physical goal error plus duration, constraint risk along milestones, and calibrated uncertainty. Avoid double-counting the immediate goal cost so strongly that no preparation can win. Include a stopping option and remaining episode budget.

Test a designed development case where seating against the step temporarily worsens goal error but enables a subsequent pivot. Require an actual search trace and completed physical chain, plus matched flat failures/successes, before claiming hierarchy solves preparation.

### 7.2 Low level: model-based refinement and execution

L1 refines the first selected primitive within its parameter/executor contract. Re-score L2 after material parameter changes. Feasibility includes workspace, complete tool sweep, IK, intended/prohibited contacts, and predicted next-state consistency. Future simulation is prohibited inside OURS; geometry/kinematics computations are allowed.

For closed-loop L1 imagination, compute actions using predicted observations and a copy of executor state. If an open-loop approximation is used, label and measure the mismatch. Execute a bounded prefix or event-defined phase, update measured contact/state, and replan. Primitive phase persists across normal replans when appropriate; do not reset its controller state every decision and thereby invalidate its dynamics model. Abort/recovery must have finite budgets.

### 7.3 Two fairness requirements

The main flat comparator receives **the same new data, L1 geometry model, primitive repertoire, executor, physical sensors, kinematic filters, goal staging, and setup**. It differs only by lacking L2/contact-sequence lookahead. Also include a longer-horizon L1 planner that composes several operations over the same physical time, with equal wall-clock compute and equal-candidate views. Do not compare against an artificially weak historical action library and attribute the gain to hierarchy.

L1 rolled over recorded realized actions is an offline reconstruction diagnostic. The primary online comparison must predict before those actions exist. An actual-simulator candidate/sequence search is a privileged diagnostic with a finite stated budget, not a deployable method or a proof that no action exists when it fails.

## 8. Component ablations and baselines

Factorize experiments rather than running an unbounded Cartesian product. Complete the decisive causal chain on the one-third suite; expand primary comparators to the whole benchmark after promotion. Use multiple independent roots and at least three training seeds for the final central model comparison when feasible, reporting any shortfall.

| Component | Required comparison | Primary evidence |
|---|---|---|
| Historical progress | Frozen ours36, strongest applicable historical variant, and relevant ours37 arms | Paired stable success, losses, time; identical physics or disclosed rerun |
| Primitive/controller repair | Old library/executor vs new library/executor under a common flat planner | Which physical capability improved before hierarchy |
| Root diversity | Ordinary vs diverse roots, uniform continuation | Transition diversity and model/control gain per charged budget |
| Graph guidance | Uniform vs local G vs fine GR vs coupled graphs, common roots/proposals | Rare-transition error, ranking regret, control |
| Geometry | ID legacy vs explicit global geometry vs global + local contact geometry | Held-out instance/combination error and control |
| Model/executor agreement | Matching-version training vs labeled legacy mismatch diagnostic | Endpoint/ranking degradation due to contract mismatch |
| Macro model | Matched flat L1 vs full L1+L2 | Primary hierarchy contribution |
| Longer horizon | Long-flat L1 vs macro hierarchy, same time span | Success versus computation/compounding error |
| Contact graph | Generic temporal hierarchy vs explicit contact-graph hierarchy | Benefit of contact representation/search |
| Preparation coverage | L1-top-k macro gate vs route-balanced high-level proposals | Preparatory actions selected and completed |
| Contact feedback | Full executor vs phase/force feedback removed, common planner | Pivot retention, recovery, stable release, success |
| Uncertainty | Remove collection uncertainty and planning uncertainty separately | Acquisition efficiency, calibration, safety/success tradeoff |
| Architecture | Ensemble MLP vs conditional diffusion L2, matched information | Distribution/ranking accuracy and actual decision latency |
| Extrinsic dexterity | Bare gripper/tool × fixture/no fixture on paired starts | Fixture-assisted wins/losses and physical pivot evidence |
| Configuration selection | Universal fixed, category fixed, geometry, WM adaptive, random | Common-task selected-configuration success and regret |

Priority: new flat vs old flat; hierarchy vs matched new flat; diverse roots vs ordinary; coupled graphs vs fine-only; geometry and complete composition; then remaining diagnostic ablations. Do not hide negative interactions behind the full method's aggregate score.

For related-work context, retain primary-source references already reviewed in earlier phases: [PETS](https://arxiv.org/abs/1805.12114), [HWM](https://arxiv.org/abs/2604.03208), [PlayPolicy](https://arxiv.org/abs/2610.22340), [D-MPC](https://arxiv.org/abs/2410.05364), [CMGMP](https://arxiv.org/abs/2105.14431), [extrinsic contact-mode control](https://arxiv.org/abs/2405.18214), and [OmniReset](https://omnireset.github.io/). Read exact methods before adapting them. PETS-style flat ensembles, a generic HWM-inspired hierarchy, and diffusion prediction are relevant controlled adapters. Label adapters and observation/embodiment differences; never claim a full reproduction merely from a borrowed component.

## 9. Gates, substantial improvement, and iterative decisions

Write hypotheses, primary endpoints, sample sizes, seed lists, and tests before inspecting results. The numerical bars below are proposed development criteria implementing the user's request for substantial improvement, not prior evidence.

### Gate A — physics and executor

Pass collision/contact/attachment, root validation/restoration, lineage/split, action-conditioning, abort/duration, and interrupted-resume checks. On a held-out local primitive probe across several tools/objects, demonstrate repeated legal table and step pivot transitions where feasible, including at least 10 completed transitions of each feasible route family rather than one curated clip. Publish all attempts and denominators. If no family is repeatable, improve its geometry/controller before large training; continue working instead of declaring the phase closed.

### Gate B — model and composition

On fixed development roots with non-motion, sliding, pivot, unstable, contact-loss, release, and failed segments, measure endpoint/milestone SE(3), velocities, duration, physical transition confusion, distributional scores, calibration, and candidate-ranking regret. Require meaningful improvement over no-motion and geometry-only prediction and useful action ranking. Target at least a 15% reduction in face-transition endpoint error or ranking regret versus the declared online-feasible comparator, without a material broad-state collapse. Freeze the primary metric before evaluation.

Separate one-primitive ranking, teacher-forced second-primitive prediction, and fully imagined composition. Require two-step imagined prediction to retain useful ranking on preparation-plus-pivot cases. Check smallest training-set overfit and action-sensitivity tests before expensive runs; inability to learn even a tiny deterministic subset is an implementation/conditioning warning. Run data-size and mode-balanced learning curves before concluding irreducibility.

### Gate C — one-third end-to-end development suite

Complete paired measurements on `SMOKE38_DEV`. Target:

- stable face-change success at least **15 percentage points above the matched short-horizon L1 controller**;
- stable face-change success at least **10 percentage points above the strongest applicable historical reference**;
- overall stable task success at least **5 percentage points above matched flat L1**;
- no more than 2 percentage points worse object-loss rate, and no unexplained force/latency regression;
- gains distributed across geometries and route families, not supplied by one easy asset pair.

These are meaningful improvement targets, not permission to change task filters or tolerances. Report paired confidence intervals and discordant counts, with clustered uncertainty at independent scene/root/task groups as appropriate. If a target is missed, diagnose and run a materially new development round. Keep the previous version's results. Do not require uncertain tiny-sample gains to meet confirmatory significance before gathering the planned one-third denominator.

### Gate D — complete benchmark and confirmation

Freeze method/data/weights/checkpoints after development promotion, then complete `FULL38`, including its untouched portion, with paired historical and matched-flat comparators. Central confirmatory contrasts are hierarchy vs matched short-horizon L1, hierarchy vs applicable historical best, and coupled-graph collection vs fine-only collection under the same learned/planning architecture. Predeclare multiplicity handling and report effect sizes/intervals. Seek positive confidence bounds on the main success differences, not only favorable point estimates.

If a locked test fails, publish that failure and continue development on allowed data. A revised method requires a fresh confirmatory set for a new claim; preserve the old full-benchmark result. If collection alone has no gain, state that even if hierarchy helps. If only the new primitive improves, credit the primitive and keep the hierarchy hypothesis open.

### Tool/grasp selection after freezing the inner controller

Evaluate universal-fixed, category-fixed, adaptive WM selection, geometry-only, and random feasible selection on common deployment tasks and candidate sets. Select fixed configurations using adequate development support, not 1–4 labels. Include category-only, grasp-only, and joint selection where informative. Primary fixture choice is route selection within a given scene; physical fixture-layout selection is a separate setup-choice experiment with admissible [0,10] mm layouts and equal budgets. Do not conflate those claims.

## 10. Self-improvement program: minimum 20 active hours, then continue

Use this order as a flexible minimum program, recording overlap and actual time. Do not time-box a prerequisite into an untested placeholder.

| Approximate active stage | Work and durable evidence |
|---|---|
| 0–2 h | Audit artifacts/code/resources; freeze benchmark/splits and contracts; implement source isolation and resume ledger |
| 2–6 h | Geometry repair as needed; top-edge/low-step and direct-table pivot control; diverse stable/transient root generator; physical traces |
| 6–11 h | Broad fresh collection, branch/restore validation, root/graph visual inspection, geometry encoders and first L1/L2 training |
| 11–15 h | Targeted recollection from errors and pivot/slip boundaries; retrain; same-candidate/composition diagnostics; second development hypothesis |
| 15–20 h | One-third paired controller/ablation evaluation, further corrective iterations, graph-growth/WM/control video evidence |
| Beyond 20 h | Continue until development targets and complete-benchmark confirmation, selection evaluation, important ablations, and artifact QA are completed; revisit failures with new hypotheses as needed |

This is not an automatic stop at hour 20. Do not spend the entire period rendering old trajectories or training indistinguishable models. Maintain a decision ledger per round: hypothesis → predicted observation → experiment → measured result → keep/revise/reject → next highest-value action. At least two acquisition/model-update rounds should connect model errors back to collection. Repeated failure of one component changes the experiment, not the truthfulness of reporting or the agreed success criteria.

## 11. Visual evidence: every component should be understandable

Artifact root: `interesting_results/308/`; rebuildable quantitative/page inputs under `results/phase_3_8/`. Reuse established renderers and repository video rules. Produce substantial evidence while experiments progress; allocate resources so rendering does not block collection/training.

### 11.1 Long graph-growth documentary — specifically required

Create a chronological, multi-part video showing how actual play exploration grows. Target at least **20 minutes total of distinct, real collection footage**, split into readable chapters if necessary; do not extend duration by slowing simulation or duplicating footage. Accompany it with a browsable local graph viewer where practical.

- Each fine node has a rendered simulation thumbnail at its measured state; the active node expands to a full-size scene view.
- Each macro node shows support/contact configuration and associated fine nodes; colors identify root family, physical mode, and measured/model status.
- When an edge is explored, play the actual action segment in simulation, synchronized with its traversal/highlighting in the graph. Show primitive parameters, elapsed ticks, contact events, and actual endpoint.
- Show multiple children, failures, local continuation, reset to an older node, and later bridging between useful neighborhoods. Distinguish synthetic root insertion from executed physical edges visually and in captions.
- A reset is a labeled reset with no action edge. If a long collection interval is omitted, use an explicit edit/time jump; no fabricated continuous tree expansion.
- Provide scene-linked IDs/timestamps so every displayed node/edge can be traced to snapshots/trajectories. A global overview may cluster nodes for readability, but every underlying node retains an inspectable scene record. Use on-demand full-resolution rendering if storage is limiting.
- Include separate root-gallery chapters: near-step seating, different support faces, edge-balanced states, contact-loss boundaries, insertion entrances, ordinary starts, and rejected invalid roots with reasons.

### 11.2 WM prediction evidence

On common held-out initial states and identical proposed primitives, show actual simulator rollout beside L1, geometry-macro MLP, and diffusion where available. Use real geometry and matched times. Render predicted object/tool pose and contact hypotheses, error/uncertainty bands, macro milestones, termination, and imagined second-primitive outcomes. Endpoint-only models must be shown as endpoints/keyframes with unmodeled intervals labeled; do not interpolate a visually smooth motion and call it a predicted trajectory. Include calibration failures and opposing modes, not just average-error successes.

### 11.3 MPC and execution evidence

Show the competing direct-table and step-assisted plans, temporary goal-error increase during preparation, predicted contacts/support, selected route, measured pivot/slip/force, replan, release, and final stable goal. Include a contact-force/time/rotation panel and clean scene version. Show why a rejected route failed feasibility or was predicted worse.

### 11.4 Dozens of paired task comparisons

Produce at least **36 distinct paired scenarios** when available, selected by a frozen stratified sampling rule across tasks/tools/objects/grasps/fixtures and matched starts/goals/seeds. Show ours, strongest historical reference, matched flat L1, and relevant ablations side by side. Publish an additional explicitly curated improvement gallery when OURS wins, plus regressions and shared failures. The user wants to see superior behavior; earn it experimentally and show it where observed, without replacing the unbiased gallery or numerical denominator. If fewer than dozens of wins exist, state that and continue improvement; never manufacture wins.

Follow native-resolution, CRF ≤23, **1.0× simulation-time playback**, current/goal sidebar, depth-correct positional markers, simulated force channels, synchronized terminal freezes and 0.4-s white separators. Keep original data and full-resolution video copies under `308`. Build the 3×3 main mosaic with six seen and three genuinely unseen panels when those strata exist; use distinct episodes, curated two-thirds successes then one-third failures, and label this selection. Also provide the repository's 2×3 task/style overview. Long graphs/videos may be split at native quality. QA every part and sampled beginning/middle/end frames; native timing must be checked against simulator timestamps.

## 12. Resumability, resources, and handoff

Audit active jobs before launch. Use isolated Phase 3.8 source/config/output snapshots so running workers never import a partially edited executor/model. Source changes create a new run/version. Historical experiments remain immutable. Use supported guarded workers and actual RAM/GPU/disk limits; do not assume all cores or GPUs are free. Forecast new state archives, checkpoints, thumbnails and videos; stream rendering and cache/deduplicate geometry. Stop new allocations before reserve exhaustion, preserve progress, and do not delete unrelated data.

Implement one tested resume entry point rebuilding pending work from validated outputs, with unique trial IDs, atomic writes, checksums, and stale-worker reconciliation. Checkpoint collector archives/frontiers/root generator RNG, model/optimizer/scheduler/RNG/data cursor, budgets, experiment queue, and active model/fallback state. Save per completed segment/trial and at bounded training intervals (initial target ≤5 minutes). Hard interruptions may repeat the current unit, never invalidate completed work.

Test graceful stop and hard interruption on a disposable Phase 3.8-owned mini-job before long runs. If transient physics cannot be restored exactly mid-trial, restart only the incomplete trial; do not splice incompatible states. Log laptop suspension separately; do not modify sleep settings or acquire remote compute without authorization.

Update phase documentation at least hourly and artifact progress around completed cells. A session/context/model switch resumes from `HANDOFF_38.md` and the actual ledger. Preserve the minimum effort accounting across resumes and fallback models. No old 12-hour deadline applies to this phase.

## 13. Required files and final decision

Create/maintain `PLAN_38.md`, `METHOD_38.md`, `RESULTS_38.md`, `FAILURES_38.md`, `RUN_LOG_38.md`, `HANDOFF_38.md`, frozen benchmark/split/controller manifests, root/graph schema, baseline adaptation notes, and machine-readable tables. Keep [METHODOLOGY_AND_VALIDATION_38.md](METHODOLOGY_AND_VALIDATION_38.md) readable in both English and Chinese, with prospective versus implemented/verified claims clearly marked. The page and report must resolve to raw records and source/data/model/executor hashes.

Final analysis must answer separately: did new primitives work; did diverse roots improve learning; did two graphs improve useful acquisition over fine-only guidance; did explicit geometry improve transfer; did the matching executor make macro predictions useful; did hierarchy beat matched flat and long-flat MPC; did uncertainty/diffusion help; did tools/fixtures confer measurable capability; did WM improve tool/grasp choice?

The intended technical contribution is an aligned system for **geometry-conditioned, task-agnostic contact-transition learning and planning**, with evidence linking acquisition to prediction to control. Individual primitives, PointNet, diverse resets, ensembles, diffusion, and hierarchical MPC are established ingredients. Novelty must be supported by the coordinated mechanism and controlled results. Continue improving until the requested advantage is established or an explicit external/user stop prevents further work; always preserve and report the actual evidence, including remaining gaps.

## 14. User amendments during execution (recorded verbatim in substance; 2026-11-13)
- 10:40 CET — **Hybrid controller.** Compare a hybrid method with ours36 and the old hierarchical method: the frozen MPC36 local planner (dense geometry-conditioned proposals, deterministic geometry pre-ranking, strict feasibility filtering, L1 ensemble rollouts, CVaR scoring with object-loss / edge risk, baseline anchoring that always retains the best flat-MPC36 action) under L2 contact-route planning (table pivot / seat → fixture pivot / poke → pivot / face change → yaw → position), with an uncertainty-gated L2 route cost and short-chunk hybrid execution (free motion 2–5 ticks; contact mode with force regulation, pivot verification, support-slip detection, contact-loss recovery, bounded retry). If it beats the old ours38, it becomes ours38. (Implemented as scripts/v38/eval38.py `run_hyb`, controllers hyb38 / hyb38_w36 / hyb38_w36_g0.)
- 11:00 CET — **Fixture-leaning play (arm F, wm38b, ours38b).** Play data should reset more diversely: more often near the fixture, especially with an object edge aligned with the fixture and different surfaces facing upward; in that case actions biased toward pushing the object at different side locations toward the fixture aiming to flip; this leaning–pushing–pivoting behaviour should take a larger share of play. Redo collection with this strategy integrated with the prior best play strategy (coupled arm E); train wm38b; control with the hybrid controller = ours38b; test against ours36, ours38 and the previous world models. (Implemented as roots38 families fix_edge / fix_lean with mixture MIX_FIXTURE, play38 arm F proposal bias FAM_W_F toward the fixture, scripts/v38/after_F.sh.)
