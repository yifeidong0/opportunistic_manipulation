# Phase 3.11 — Coverage-first, geometry-conditioned hierarchical manipulation

Status: execution specification, not an experiment report. Prepared 2026-11-17. Research has **not** been launched by creating this document.

## 1. Mission and execution contract

Execute Phase 3.11 autonomously for **at least 20 hours of active research wall time**, beginning when Claude starts execution. This is a minimum, not a deadline: extend execution if the required comparisons are unfinished and resources permit. Count implementation, diagnostics, collection, training, evaluation and artifact production; do not satisfy the requirement with sleep, duplicated trials, playback padding or accumulated parallel-worker hours. User interruption and resource/safety constraints override the minimum. A stopped run must be resumable, with unfinished work explicitly recorded. Never promise a performance level or statistical significance before measuring it.

Here, RSI means an evidence-driven research self-improvement loop: diagnose → propose one falsifiable change → implement/test → compare on development data → retain or reject → record the decision. It does not authorize changes to agent permissions or unrelated software.

The scientific priority is:

```text
Improve primitive and proposal coverage
  → reliable first-tip, second-tip and table-edge routes
  → measure same-pool and sequence-oracle coverage
  → collect matched physical transitions
  → train geometry-conditioned L1 and L2 dynamics
  → learn and validate candidate ranking
  → test closed-loop generalization, safety and efficiency.
```

Do not repeat the previous pattern of retraining a model before checking whether the action library contains a physically useful continuation. Larger horizons do not compensate for missing second-tip actions; larger datasets do not necessarily improve decision quality.

Required outputs are a working, tested pipeline; an auditable maximum-library comparison; retained positive and negative variants; visualization of collection, prediction and execution; and an updated paper that separates proposed method from demonstrated evidence. The companion paper currently describes a **proposed** method, not a completed Phase 3.11 system.

## 2. Repository, writing and resource rules

Read `AGENTS.md`, `CLAUDE.md`, `skills/embodied-ai-paper-writer/SKILL.md`, and the relevant section playbooks before acting. Use the repository's professional robotics writing style for updates and all artifacts. Follow `robotics-paper-editing` when available; preserve revised LaTeX paragraphs as comments. The user's Phase 3.11 request supersedes older phase-specific destinations, not preservation rules.

Use only these new phase destinations for new work:

- `docs/cross_effector_wm_3_11/`: this canonical execution plan, methods, results, run log, manifests, handoff and paper.
- `src/opportunistic_play/phase311/`: implementation and versioned configuration.
- `scripts/v311/`: tested launchers, resumable queues, diagnostics and analysis.
- `results/phase_3_11/`: immutable manifests, data, checkpoints, trial records and analyses.
- `interesting_results/311/`: videos, figures and artifact index.

Preserve Phase 3.9/3.10 code, records, models and user changes. Use adapters and explicit configuration instead of editing historical evaluators. Do not automatically commit, push, publish externally, overwrite checkpoints, terminate unrelated applications, or remove old artifacts. Inspect existing jobs before launching a new queue.

At startup, log branch/commit, dirty-file inventory, active research jobs, available RAM/VRAM/disk, simulator versions and Python environment. Inspect resources before every large job and periodically during it. Chrome and other user applications may be running. Start conservatively with one GPU training process and a small CPU simulation pool. Determine concurrency from measured peak memory, not core count. As initial safeguards, retain at least 10 GiB available RAM, 2 GiB unused VRAM when applicable and 5 GiB free disk; increase these reserves if measured peaks require it. Free disk was approximately 13 GiB when this plan was drafted: verify again and forecast data/video growth before committing to a large run. If reserves cannot be maintained, checkpoint and pause that job; continue safe analysis, then report the real resource blocker rather than deleting prior data.

Use bounded jobs, atomic record writes, unique run IDs and completion sentinels. Save queue state and training checkpoints regularly. SIGINT/SIGTERM should finish or mark the current unit and flush records. Record elapsed active time and downtime separately. On restart, verify manifests and resume incomplete units without silently rerunning completed trials. Do not assume access to another model/provider or promise automatic model switching.

## 3. Evidence to carry forward, not reinterpret as success

Read the full, final `docs/cross_effector_wm_3_10/RESULTS_310.md`, especially §§14–19, together with `HANDOFF_310.md`, `CONTROLLERS_310.json`, the original `PLAN_310.md` and the linked raw records. Later overnight addenda supersede earlier status statements in `METHOD_310.md` and early report sections.

Relevant findings that motivate this phase:

- The historical anchor remained stronger than the new ranking/fine-tuning variants. Wider shortlists, more samples and an explicit intermediate-orientation heuristic did not establish an improvement.
- On the development two-tip diagnostic, many failures occurred before the first tip; others completed the first tip but failed the second with substantial time remaining. Longer episodes alone are therefore not a demonstrated fix.
- The original large tabletop's physical edge was outside reach. A workspace loss boundary is **not** a physical table edge. The overnight study introduced an actual finite table and a separate edge-aware scene.
- The overnight edge controller used an **analytic** orientation prediction, not a learned edge-primitive world model. On paired edge-development trials it matched the anchor at 22/90 successes, with 23 versus 32 lost objects. On 57 paired edge-fresh trials it obtained 13 versus 11 successes, with exact McNemar p = 0.63. This does not establish a statistically significant success benefit.
- Small scripted studies suggested geometry-dependent feasibility: broad box-like targets sometimes worked; very small or tall targets often did not. These are diagnostic observations, not reliable category-wide performance estimates.
- Corrected-geometry L1 fine-tuning did not pass its held-out error gate or improve control. Lower training loss is not sufficient evidence of improved prediction.
- Snapshot field equality did not guarantee identical candidate outcomes in all replay tests. The remaining discrepancy requires investigation; do not assert a particular simulator/cache cause without evidence.
- The 47-tool maximum library, full SO(3) grasp synthesis, multiple affordance patches and a matched dual-graph collection comparison were not all completed by Phase 3.10.

All previously evaluated DEV/HOLD/FRESH panels are now historical/development evidence. They are not untouched Phase 3.11 tests. Preserve the distinction between old convex-hull collision physics and corrected convex-decomposition physics. Reproduce historical controllers in the same new scene before interpreting numerical differences.

## 4. Central method and hypotheses

Working name: **BA-H²MPC**, a geometry-conditioned hierarchical MPC retaining a strong short-horizon baseline as a candidate source. Define the name in writeups; do not substitute the acronym for a mechanism.

```text
Validated geometry + diverse frozen grasps + multiple tool contact patches
                         ↓
Contact-closed primitive repertoire shared by collection and execution
                         ↓
Physical-state graph ↔ primitive/contact-transition graph
  global diverse resets + boundary sampling + on-policy development roots
                         ↓
L1: tick dynamics        L2: executor-conditioned macro dynamics
  shared geometric context; physical-state/duration/contact predictions
                         ↓
Geometry proposals → IK/swept-contact checks → family-diverse shortlist
                         ↓
L2 route search + L1 local verification + calibrated uncertainty
                         ↓
Orientation-first MPC → measured-contact execution → settle → replan
                         ↓
Goal-independent physical transitions returned to the training archive
```

Hypotheses, all unproven for Phase 3.11:

1. Adding executable second-tip and edge-flip routes increases attainable support-face coverage under a common simulator ranker before model learning changes.
2. At a matched simulator-interaction budget, dual-graph collection covers useful contact transitions better than uniform or scripted primitive-guided play, yielding better held-out dynamics and control. Primitive-guided play is a serious competing explanation, not a deliberately weak baseline.
3. Executor-aligned L2 dynamics improves long-horizon face changes beyond the same L1 planner with identical proposals, guards, compute accounting and execution.
4. Learned edge-primitive prediction and ranking converts some added oracle coverage into closed-loop success without an unacceptable increase in object loss.
5. Geometry-conditioned models and diverse grasp/contact-patch candidates transfer beyond train-seen tool–object combinations, including explicitly held-out categories.

The intended contribution is the tested coupling of these components, not the first use of hierarchical world models, primitives, contact feedback, or environmental pivots. A nonpositive hypothesis result remains reportable.

## 5. Geometry, grasps and affordance patches

### 5.1 Physical scene integrity

Audit the maximum library and write a canonical inventory of all **47 tool identities**, target instances/categories, fixture geometries, collision/render meshes and exclusions. Do not confuse tool identities with categories or invent an object count. If fewer than 47 load correctly, repair assets where possible and report the exact unresolved inventory gap; a smaller completed suite is not the requested maximum-library result.

Use corrected convex decomposition for non-convex collision meshes; verify insertion gaps, hollows, mesh units and stable contacts visually and with collision probes. Use the real texture/material colors for rendering. Do not replace difficult tools with convex hulls without a separately labeled physics ablation. Record mesh/decomposition hashes and inertial assumptions.

Keep fixtures between 0 and 10 mm in height, with zero or one fixture unless a separately named extension is introduced. Treat tabletop boundaries and support geometry as explicit inputs even when there is no fixture. Declare a reachable physical edge and the allowed outside-table TCP corridor. Use the **same finite-table scene** for edge-enabled and edge-disabled comparisons. Do not shift starts only for the edge method. Keep edge-proximal and interior starts in the benchmark.

### 5.2 Diverse frozen attachment

For each tool, synthesize grasps across SO(3), not just horizontal/vertical poses: sample surface contact pairs, local approach directions and wrist roll; reject gripper collisions, impossible apertures, unsupported contacts, arm-limit violations and poor reachability. Use a stable-grasp proxy with declared friction/contact assumptions, and a short physical grasp validation if supported. Then retain top-k with joint quality/diversity selection, rather than top-k near-duplicates. Suggested starting target: 8–16 geometrically diverse valid grasps per tool; document actual retained counts and coverage.

Within an episode, the selected tool-to-gripper transform is rigid and frozen. It may differ across episodes and candidates. Do not model tool-in-gripper slip, tool drops from the gripper, or secretly change grasp during manipulation. Tool–target slip and target–support slip remain important. Distinguish stable-grasp validation from the deliberately idealized rigid attachment used in the main benchmark.

Test interpolation to held-out grasp poses separately from category OOD. Deduplicate transformed grasp/mesh variants before splitting. A rigidly attached collision-free pose alone is not evidence of force-closure stability.

### 5.3 Multiple contact patches

Generate a set of exposed manipulation patches from surface geometry after masking the gripper and inaccessible regions. Preserve disconnected useful patches: both hammer ends, a wrench jaw and handle end, a scoop lip and back face. Store normals, curvature/thickness, local point sets and transforms; never select patches by tool name. Jointly propose `(grasp, patch, primitive parameters)` where applicable. Carry the selected patch into both L1 and L2 context. Reject full-tool collisions, not just tip collisions.

## 6. Shared contact-closed repertoire: repair this before collecting at scale

Provide a versioned primitive interface containing family, continuous parameters, active patch, entry conditions, termination conditions, remaining time, executor version and measured termination reason. Use the **same executor** in play, counterfactual labeling, WM validation and MPC. Log navigation, contact search, execution, release and settling separately. Completion, interruption, force abort and timeout are distinct physical outcomes.

Required families:

| Family | Physical mechanism and completion evidence |
|---|---|
| Reposition | Directional contact push with bounded travel, contact reacquisition and workspace protection |
| Yaw | Tangential/eccentric pushing that changes yaw while preserving the support face when feasible |
| Table pivot | Push near an upper edge or poke/scoop near the bottom to rotate about a tabletop contact; verify rotation and pivot retention |
| Low-step pivot | Approach → establish bottom/side contact against the step → push the upper opposite edge → rotate → release → settle |
| Edge flip | Align → transport to a safe overhang → acquire from below → lift/rotate inward → release → settle → recover inward |
| Second tip | Recompute patches, pivot axis and navigation from the measured intermediate support face; then execute another feasible pivot |

Second-tip is a continuation capability, not an object-ID rule or an assumed 90° rotation. A 180° orientation error does not uniquely imply two feasible tips. Construct support-face adjacency from geometry and validate candidate transitions physically. Do not reuse the initial face's contact points after a face change.

For all contact primitives: acquire measured contact, regulate normal loading within limits, advance arcs using **measured object rotation**, pause on nonrotation, detect support-contact drift, reacquire after contact loss, bound recovery attempts, and verify release and settling. Use simulated contact forces explicitly labeled as such. Do not keep pushing through a stall simply because a reference trajectory advances.

Preserve useful baseline components: orientation-first repose staging with hysteresis (audit inherited thresholds before reuse); `kin=true` waypoint IK/workspace/full-tool swept-collision filtering; a reserved set of strong baseline proposals; edge-risk costs; bounded navigation without timer resets on candidate changes; no repeated identical unreachable attempts; post-tip support-face identification followed by yaw/position refinement. Test inherited components under corrected geometry, rather than treating their historical scores as directly comparable.

### 6.1 Edge-flip integration contract

1. Determine a geometrically plausible pivot axis and orient the object relative to the physical edge. Include the yaw-alignment cost and reachability in planning.
2. Check extent across the edge, height-to-footprint ratio, available overhang, reachable under-object contact and a conservative support margin. Use geometry thresholds tuned on development only, not category/name exceptions.
3. Transport while monitoring tilt, support and drift. Tool retraction before going below the table must clear the whole tool mesh.
4. Enter only through the allowed outside-table corridor; acquire the overhang from below. Distinguish loss of lift contact from object–table slip.
5. Lift toward an inward, supported rotation with bounded force and angular lead. Abort/recover when measured contact and support disagree with the plan.
6. Release, settle, re-identify support, and choose an inward recovery or a second pivot. A first successful face change is not final repose success.
7. Log actual trajectories, path risk, durations and outcomes into both data levels. Train on partial and failed edge attempts as well as complete flips.
8. Make edge candidates compete through learned L2 predictions and L1 verification, under the same interface as table and fixture pivots. Keep the old analytic 90° predictor only as a named diagnostic baseline. Do not label an analytic edge override as learned WM control.

Initial COM-inside checks alone do not guarantee dynamic safety. During rotation the relevant contacts and support geometry change. Track the object footprint, COM, velocities, contact support and falling/recoverability indicators over the path. Avoid hard risk rules that prohibit every useful overhang, while retaining force, collision and object-loss safeguards.

## 7. Smoke tests and oracle coverage gates

The user did not supply literal pair IDs in this request. Select and freeze **8 named tool–target pairs** from the audited library, spanning broad boxes, tall targets, small targets and non-convex targets; include thin, rounded and asymmetric tools. Write actual IDs and selection reasons to `SMOKE311_manifest.json`. Use at least four diverse valid grasps per pair. Do not cherry-pick only pairs already known to work.

For each pair enumerate a finite coverage grid: validated stable support faces, four yaw bins, interior/fixture-proximal/edge-proximal positions, reachable fixture arrangements, and ordered initial/goal support-face pairs. Include no-face-change, one-transition and multi-transition routes. Continuous configuration-space coverage cannot be certified by a finite smoke test: state the grid and exclusions explicitly. Infeasible cells remain visible, with geometry/IK evidence, rather than being removed after a method fails.

Produce per-pair heatmaps and inspect videos of proposed **and rejected** actions. Log: raw proposals → feasible proposals → shortlist → selected action → measured physical transition. A visually reasonable action and a goal-reaching action are separate judgments.

Use three complementary oracle diagnostics:

- **O1 same-pool:** identical frozen candidate set, executor, horizon and goal cost; replace learned predictions with independently simulated physical outcomes. This isolates ranking/prediction conditional on the pool.
- **O2 expanded-pool:** common simulator ranker applied to old versus new proposals. This isolates coverage. Charge all exploratory simulator interactions and report the larger search cost.
- **O3 sequence:** bounded beam/tree search over multiple executed primitives, with reachable intermediate states, settling and total duration. This tests first-tip → second-tip routes that a one-primitive endpoint cannot reveal.

Simulator search is privileged and not a deployable controller or a mathematical upper bound on all possible manipulation. Finite candidate pools, stochasticity and search budgets can limit it. Run simulator branches in isolated environments, never in the live evaluation scene. Validate snapshot and action-prefix replay on repeated branches, including representative edge/second-tip contacts. If repeats disagree, quantify outcome variance and use repeated samples for ambiguous candidates; do not silently choose the best repeat.

Proposed development promotion gates, to register before viewing new measurements:

- Every smoke cell has a recorded feasibility/coverage status; every claimed family has at least one repeatable physical transition across more than one geometry.
- On independently specified reachable single-tip cells, target ≥80% safe face-transition coverage; report failures rather than redefining the denominator to attain it.
- New proposals improve sequence-oracle goal coverage over the old pool by a meaningful predeclared margin (initial target +10 percentage points on the development multi-tip/edge subset), with no obvious object-loss regression.
- No teleportation, hidden grasp changes, target-goal leakage or scene mismatch; action replay discrepancy measured and acceptable for the intended comparison.

If a gate fails, diagnose and repair proposals/execution. Small diagnostic training is permitted to debug interfaces, but do not launch the full collection/retraining/evaluation pipeline and call the gate passed. Record amended gates as amendments, never retroactive successes. After local repairs, repeat a fresh smoke sample to detect overfitting to the original eight pairs.

## 8. Matched play-data study

### 8.1 Data schema and two graphs

Each tick record includes geometry references, tool grasp/patch, robot state, object pose/twist, support/contact measurements, command, local primitive stage, elapsed time and termination information. Each macro record links the entire segment to its start/end physical state, actual duration, intermediate contact events, path extrema and termination. Store transforms and units explicitly. Retain stillness and failures.

The physical-state graph stores restorable states and actually executed short transitions. The macro/contact graph aggregates observed support/contact regimes and primitive-conditioned transitions, conditioned on continuous geometry and local state. Contact labels may be computed from physics; transition probabilities/dynamics are learned. Do not call hand-authored modes an entirely learned graph. A coarse graph edge is only a proposal prior: it does not certify feasibility for a new tool, grasp or pose.

Global resets must sample across the archive, not only the best of the latest children. Keep nonzero uniform sampling; balance novelty, under-visited transitions, moderate model uncertainty and recoverable failure boundaries. Log the reset distribution and each selected node's rationale. Protect against repeatedly sampling irrecoverable falls or a single high-uncertainty region.

Use ordinary stable roots, fixture-proximal roots, edge-proximal roots and carefully validated edge-standing/intermediate roots. Directly synthesized unstable roots are privileged training resets, not proof of natural reachability. Label their provenance, descendants and connectivity. Evaluate from ordinary starts; do not initialize test episodes to a solved intermediate state. Keep root lineages intact in train/validation splits.

### 8.2 Required matched collectors

All core collectors share the geometry inventory, initial root pool, primitive executor, action parameter ranges, reset opportunities, rendering settings and **charged simulator-tick budget**. Match interaction costs, not only episode or saved-row counts; include aborted actions and replay/branch validation. Use three independent collection/training seeds where resources permit; one seed is explicitly preliminary.

| Collector | Action/continuation policy | Reset policy |
|---|---|---|
| U — uniform play | Uniform samples from the common primitive/parameter library, plus the common random-interaction mixture | Uniform eligible archive/root sampling; no graph novelty or uncertainty weighting |
| P — primitive-guided play | Scripted, parameter-varied reposition/yaw/table-pivot/step-pivot/edge-flip/second-tip sequences, plus random interaction | Same reset budget and eligible pool; family-balanced roots without learned graph priorities |
| G1 — state-graph play | Coverage/uncertainty-guided short branching using the common library | Global diverse state-graph resets; no learned macro-transition prioritization |
| G2 — dual-graph play | G1 plus prioritization of under-covered primitive/contact transitions and continuation opportunities | Global diverse resets using both graphs; not local best-child continuation |

Suggested initial common mixture: 80% primitive-parameter actions, 20% bounded random interactions. Register exact distributions before collection. P may sequence primitives, but must not receive benchmark goals, privileged success labels or a larger action library. U is uniform **within the common action space**, not a claim about uniform sampling of all physical states. An additional raw tick-random baseline can be informative but changes action-space structure and must be labeled separately.

Run two analyses: (a) the full collector comparison at equal interaction budgets, allowing reset distributions to differ as part of the method; (b) a matched-root microstudy that fixes start nodes/action proposals and changes only continuation priorities. This separates reset benefits from graph-guided action benefits. Do not describe an uncontrolled G2-versus-U contrast as isolating a single graph component.

Collect matched perturbation sets around complete successful transitions: high contact/no rotation; stick–slide boundary; fixture-contact acquisition; first-tip release/second-tip start; overhang acquisition/lift loss; stable landing/fall. Matched failures must be physically executed, not manufactured labels. Keep enough ordinary translation/yaw/stillness to avoid sacrificing general dynamics for rare transitions.

On-policy roots come only from training/development controllers, never from frozen test episodes. Ordinary collection is goal-independent with physical novelty/mode targets; if hindsight goals or explicit task-directed teachers are used, label that subset and keep it separate from claims of goal-free play. No human demonstrations are required, but scripted primitives are an explicit prior.

## 9. Train physical dynamics first; ranking second

### 9.1 Representations

Both levels encode object, tool and fixture geometry with point-cloud encoders plus local swept-contact features. Include the tabletop/edge geometry, gravity direction, grasp transform, tool patch, relative poses, contact history and relevant robot reachability state. Do not use tool/object IDs or category embeddings in the general method. IDs are metadata only; category-specific selection baselines must be named.

L1 predicts the next physical state from state, geometry, action and executor stage. L2 predicts the physical state **after the specified executor runs**, together with actual duration, termination and contact-transition/path-risk descriptors. Include remaining budget and executor version in conditioning. L2 does not predict task success or task reward. Model interrupted macros explicitly; do not train every record against an imagined full-duration endpoint.

Use a bootstrap ensemble as the initial uncertainty-aware implementation (start with three members; increase only after throughput/benefit checks). Split bootstraps by episode/root lineage. Distinguish ensemble disagreement from aleatoric noise and calibrate on held-out transitions. If endpoints are multimodal, use a contact-mode-conditioned mixture or multiple physical endpoint hypotheses rather than averaging incompatible support faces. Do not add diffusion solely for novelty before resolving data/executor mismatch.

### 9.2 Learning and diagnostics

Train on corrected geometry with complete new edge/second-tip trajectories. Compare scratch training and historical-checkpoint initialization at matched data/optimization budgets if feasible; never assume fine-tuning is sufficient. Predict rotation with a valid SO(3) representation and evaluate geodesic error. Normalize physical terms and record weights. Keep a replay mixture to protect translation/yaw, and report both balanced-contact and natural-distribution metrics.

Evaluate no-motion and simple analytic primitive predictions; L1 one-step and free-running error; L2 endpoint and duration error; errors at support changes; path-risk/contact calibration; L1/L2 consistency on the **same executed segments**; and fixed-pool ranking regret/top-k useful-transition recall. Stratify by primitive, motion magnitude, geometry, grasp, ID/OOD and first/second tip. Report median, mean and tails: a better median can coexist with worse mean or control.

Rank only after useful actions exist. If adding a ranking loss, generate candidate groups from identical restored roots and identical executor semantics, with repeated labels where simulation noise matters. Keep all siblings in one split. Physical prediction remains the main objective; any hindsight-goal ranking auxiliary uses training goals only and is a separately ablated variant. The main goal-independent model must remain usable with new goals without retraining a success classifier.

Pre-register offline promotion: improved held-out physical prediction and useful-candidate recall/regret with no material non-face regression. A model failing this gate may receive a clearly labeled diagnostic control run, but is not automatically the new default.

## 10. Hierarchical MPC and adaptive episode limits

At each replan, form multiple table/fixture/edge routes from measured support geometry. Search the macro graph and instantiate continuous primitive parameters. Apply IK waypoint walks, workspace guards and full-tool swept-collision checks. Preserve a family-diverse shortlist and baseline proposals so a low-confidence L2 score cannot remove all alternatives. Log both pre-filter and post-filter coverage.

L2 imagines physically executable macro sequences with duration accumulation. L1 validates near-term actions/contact and checks path risk. Score goal-state error, time, uncertainty, loss/collision risk and continuation feasibility. Do not reward a cosmetically closer orientation that leaves no reachable next contact. Keep uncertainty treatment calibrated; blanket rejection of novel but feasible pivots can recreate the coverage bottleneck. Execute only the first bounded primitive segment, then reobserve and replan.

For repose, prioritize orientation/support-face change, then refine yaw and position while maintaining orientation. Use hysteresis to avoid stage chattering. After each tip, settle, re-estimate support and regenerate candidates. Choose table pivot, step pivot or edge flip by feasible predicted trajectories and cost, not object labels. Edge preparation may temporarily increase goal error; a macro sequence must be long enough to represent its preparation and return to support.

Episode limits should reflect task complexity **without giving OURS more time than baselines**. Register a deterministic function of the initial task/geometry and common support-face analysis, applied before any controller runs. Suggested development defaults (seconds of simulation; convert with verified control rate):

| Initial task class | Suggested cap |
|---|---:|
| Reposition, no support-face change | 30 s |
| Yaw-only reorientation | 45 s |
| One support-face transition | 90 s |
| Multiple transitions or ambiguous long route | 150 s |
| Repose after required face change | Add 30 s, total capped at 180 s |

These are planned starting values, not historical measurements. Settle/recovery/navigation consume the same budget. If the common initial-scene classifier assigns an edge-preparation allowance, give it to every method for that scene. Do not extend an individual episode because one controller is failing. Report success versus consumed time and an additional common 60 s truncation score so any gain from a longer cap is visible. Navigation/primitive limits remain bounded even in long episodes; switching proposals must not reset their timers. Longer caps supplement, not replace, better second-tip coverage.

## 11. Full-library, ID/OOD and selection protocol

Freeze fresh manifests after development and before the final evaluation. Audit duplicates by instance mesh, grasp transform, root lineage and task template. Categories must follow an explicit ontology; merely changing an instance ID does not create unseen-category OOD.

Use a primary **480-distinct-scene panel per method**, exceeding the requested minimum of 400 episodes. A scene includes tool, grasp, target, start/goal, fixture/edge geometry and task. Evaluate the same 480 scenes for every primary method; a second execution seed gives 960 episodes, not 960 unique scenes. Do not reach 400 by counting candidate simulations or repeated seeds of a tiny panel.

Suggested split: 160 ID scenes (train-seen geometry, new configurations), 160 unseen-instance scenes in seen categories, 160 category-OOD scenes. In the last stratum, distinguish held-out target categories, held-out tool categories and jointly held-out categories/compositions; report counts and overlaps. If the actual library cannot support a clean category split, report the restriction rather than relabeling instance OOD. Allocate scenes to cover all 47 tools, targeting at least eight scenes per tool across the panel where valid, with task/geometry balancing. Hold all versions of a held-out category out of collection, learning and hyperparameter tuning. Report the inventory represented in each stratum.

Use reposition, reorientation with/without face change and repose, with zero/one low fixture and interior/edge-proximal starts. Freeze pre-controller feasibility checks once, shared across arms. Policy-specific IK failure, collision, timeout and object loss count as failures, not exclusions. Infrastructure interruptions may be rerun with a linked record; unexplained missing trials remain visible. Primary accounting is intention-to-evaluate over the frozen valid manifest, with any historical paired-valid analysis secondary.

Separate controller evaluation with a **given frozen tool/grasp** from downstream selection. On a fresh selection panel of at least 400 scenes per selection method, compare a universal fixed configuration chosen on training/dev, category-specific selection from training/dev, geometry-conditioned learned selection and a privileged simulator selector. Optionally include random feasible selection. Fix candidate sets and selection compute; include all tested grasps/patches and fixtures in the provenance. A target-category-conditioned selector is not category-agnostic. Never choose the universal best tool or tune a selector using final-test success. If fixture layout is optimized, expose the same candidates to all selectors and report it as an additional choice, not a hidden advantage.

## 12. Mandatory comparisons and causal ablations

Every method advertised in the **full benchmark** receives the same ≥400 distinct scenes; default 480. Smaller diagnostics must be labeled smoke/development, not substituted for a completed baseline.

| Method | Controlled contrast |
|---|---|
| Historical anchor port | Strongest reproducible historical controller in the corrected, common finite-table scene; original checkpoint retained |
| H-U | Full new hierarchy trained on uniform play |
| H-P | Same hierarchy trained on primitive-guided play |
| H-G1 | Same hierarchy trained on state-graph play |
| H-G2 / OURS | Same hierarchy trained on dual-graph play |
| Flat-G2 | Same proposals, data, guards, executor and risk model; no L2 macro prediction/search; do not also disable uncertainty gates |
| H-G2-no-edge | Remove the edge route only; same scene, starts and time limits |
| Simulator-H | Replace WM predictions by SAPIEN rollouts in the same hierarchy/candidate pool; record its extra compute and privileged access |

Required additional isolation studies, first on development and then ≥400 scenes if reported as full-suite methods: no second-tip regeneration; one versus multiple contact patches; restricted versus diverse SO(3) grasps; analytic versus learned edge prediction; contact-open versus contact-closed executor; fixed versus adaptive common episode caps; no macro-graph priority versus G2 at matched roots; physical-only versus ranking-augmented model. Change one mechanism at a time. Do not attribute a simultaneous repertoire/data/model/executor change solely to hierarchy.

Environmental/embodiment baselines: bare gripper and no-fixture variants on matched task manifests, with proper collision geometry and comparable action budgets. Removing a fixture changes the environment; present it as an environmental-capability comparison, not a pure model ablation. Preserve the physical table edge unless the contrast explicitly removes it. These baselines also need ≥400 episodes if presented as full comparisons.

For literature grounding, compare mechanism-level adaptations of flat action-chunk WM planning and skill/macro-dynamics planning when practical. Read the original implementation before naming a reproduction. A common-state/action-space adaptation is not the published DINO-WM, SkiMo, HWM or PlayPolicy result; label it accordingly. Do not spend the first 20 hours implementing a large unrelated foundation model while leaving the causal comparisons unfinished.

## 13. Statistical claims, including the edge-flip claim

Primary quantities: settled full-task success; safe support-face transition success; object loss; time-to-goal (timeouts censored/reported); maximum force; candidate/sequence coverage; decision latency; and error/ranking metrics. Define pose tolerances, symmetries and settle dwell from the audited task specification and freeze them before testing.

Pre-register H-G2 versus H-P/H-U and H-G2 versus Flat-G2 as the principal mechanism contrasts. Use paired outcomes, paired confidence intervals and appropriate tests; account for repeated seeds of the same scene and shared object/tool identities. Exact McNemar is suitable for one binary outcome per independent paired scene; use clustered paired resampling/sign-flip analyses for repeated scenes/seeds and report category-level robustness. Correct the declared family of multiple primary tests, e.g. Holm. Report effect sizes and intervals even when p ≥ 0.05.

For the table-edge claim, add a **fresh edge-eligible panel of at least 400 distinct scenes per compared method**, unless the main panel already contains that many independently specified eligible edge tasks. Compare learned edge-enabled versus no-edge under the same finite table, starts and budgets; separately compare the analytic edge predictor. Eligibility is geometric and fixed before any method runs. Report both eligible-subset and broad-suite effects. Use development discordance rates for a power calculation and expand the preregistered sample size if necessary before opening the test. Four hundred episodes does not guarantee power or significance. Do not continue sampling until p < 0.05 or select only favorable object categories afterward.

A positive edge claim requires a measured success improvement with uncertainty supporting the claim and no unacceptable safety regression. An initial proposed safety margin is +3 percentage points maximum object-loss increase; register the actual margin and uncertainty rule before testing. If success is unchanged but loss falls, report a safety benefit, not a success benefit. If the oracle improves but OURS does not, localize the prediction/ranking/execution gap instead of declaring the repertoire ineffective.

## 14. Minimum 20-hour research loop and completion gates

The following allocation is a starting schedule, not a reason to skip a failed gate:

| Active elapsed time | Priority and required evidence |
|---|---|
| 0–2 h | Inventory/provenance/resource audit; reproduce anchor; fresh split design; scene/restore tests |
| 2–6 h | Eight-pair coverage grid; second-tip and edge fixes; oracle coverage and contact videos |
| 6–10 h | Matched U/P/G1/G2 data collection, graph diagnostics and quality gates |
| 10–13 h | L1/L2 training, calibration, fixed-pool ranking and executor-alignment checks |
| 13–18 h | Paired development control, one-change RSI rounds, freeze candidate and final manifests |
| 18–20+ h | Full-library evaluation, statistical analysis, selection panel, artifact QA and handoff |

Measure per-episode throughput early and forecast total GPU/CPU-hours for the required matrix. The full matrix may exceed 20 hours: extend responsibly, do not silently reduce each method below 400 scenes or omit failed arms. Launch final tests only after development choices are frozen. During development, keep a decision ledger with hypothesis, changed variable, matched comparison, result and keep/reject reason. Once a final test is read, do not tune on it; a revised method requires a new untouched confirmation set.

If no improvement appears, inspect in order: invalid scene/geometry → absent candidate → rejected useful candidate → first-tip/second-tip execution failure → insufficient lookahead → wrong macro/tick prediction → misranking/calibration → time/settling accounting. Use representative matched failure videos and counters, not speculation. Retain a strong fallback; never replace the default merely because the latest variant is newer.

Mark complete only when the requested scope is actually measured, or explicitly hand off an incomplete phase with remaining counts and blockers. Spending 20 hours alone is not scientific completion; achieving significance is not a required stopping condition.

## 15. Artifacts and reproducibility

Maintain `METHOD_311.md`, `RESULTS_311.md`, `RUN_LOG_311.md`, `HANDOFF_311.md`, machine-readable controller/dataset manifests and a completion matrix. These are execution outputs, not files to fabricate with results before running. Every result links raw records, commit/dirty diff, seed, scene hash, checkpoint and executor version. Save per-method numerators/denominators for every split.

Required artifacts:

1. Pairwise smoke coverage: support-face/yaw/grasp/region heatmaps, proposed/rejected action overlays and reachable versus unknown cells.
2. Dual-graph growth: a long chronological video showing each sampled node's simulation scene, its parent/reset provenance, executed edge/action and macro transition. Distinguish synthesized roots from physically reached nodes. Show U/P/G1/G2 at matched charged interactions.
3. WM visualization: same-start true versus predicted trajectories, L1 and L2 endpoints, uncertainty, contact transitions and duration. Include edge/second-tip errors, not only easy translation. Predicted ghost poses must never be presented as physical rollouts.
4. Paired controller video: dozens of identical scenes with OURS, flat, historical anchor and simulator planner; include wins, ties and failures. Label curation; it is not an unbiased success-rate estimate.
5. Main overview: the repository-standard 2×3 task/annotation layout plus focused edge/second-tip galleries; preserve full-resolution local copies in `interesting_results/311/`.

Follow all `CLAUDE.md` video rules: real object textures, goal ghosts/sidebar, simulated tool–target and fixture–target force channels, 1.0× simulation speed verified by timestamps, synchronized terminal-frame holds/white separators, clean and annotated versions, readable native resolution and CRF ≤23. Log long-video duration and disk forecast. Aim for ≥20 minutes of genuinely diverse graph/play evidence if storage permits; do not loop clips or slow playback to manufacture length. Split videos when necessary instead of deleting prior artifacts or reducing quality silently. Never publish externally without the relevant authorization.

## 16. Paper maintenance and RSS requirements

The companion `paper/main.tex` follows the Phase 3.10 title and modular manuscript organization, but uses the **official RSS template** instead of Phase 3.10's custom article margins. `paper/PAPER_SKETCH_311.md` is a human-readable companion. Keep the exact user title:

**Object Manipulates Object: Opportunistic Manipulation with Held Object via Hierarchical World Model**

As verified on 2026-11-17, RSS 2027 Stage 1 requests up to five pages of technical content plus one page of references. The user explicitly requests **no experiment section**. Keep introduction, related work, problem/hypotheses, method, limitations and conclusion; no experiment/setup/results section or fabricated quantitative outcome. Detailed evaluation belongs in this execution guide. Keep hypotheses falsifiable within the technical narrative without adding a disguised experimental-results section.

Do not modify official font sizes, margins or spacing; omit page numbers, draft markings, acknowledgments and identifying metadata. Do not depend on supplementary material or external project websites to make the method understandable. Keep references accurate and relevant. The PDF currently represents a proposal, not a submission-ready validated result; add an actual assigned paper ID only when one exists. Recheck venue rules before submission.

Sources: [RSS author FAQ](https://roboticsconference.org/information/author-faq/), [RSS call for papers](https://roboticsconference.org/information/cfp/), [official LaTeX template](https://roboticsconference.org/docs/paper-template-latex.tar.gz). Run the writing skill's convention audit and page audit (limit 5), then independently verify the RSS small-cap reference heading/page count if the generic audit misses it.

## 17. Final autonomous handoff

Deliver a concise evidence-led summary: what changed; coverage versus prediction versus control gains; exact completed trial counts per method/split; object-loss effects; whether edge gains are significant; failures and limitations; artifact links; resource use and active research duration; and the next decisive experiment. Distinguish implemented, trained, evaluated and promoted. Do not claim 47-tool OOD validation, learned edge ranking or a 20-hour run unless their records exist.
