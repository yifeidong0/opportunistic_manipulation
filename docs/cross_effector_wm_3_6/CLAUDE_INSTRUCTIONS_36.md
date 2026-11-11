# Phase 3.6 — Graph-trained tool-conditioned dynamics and configuration selection with low fixtures

Status: execution instructions, not experimental results. Written 2026-11-11.
Execution budget: **12 wall-clock hours from the executing agent's start**, including implementation, collection, training, evaluation, analysis and artifacts.
Audience: Claude Code working in this repository. Read `CLAUDE.md` and applicable `AGENTS.md` first.

## 0. Mission and required outcome

Develop and evaluate a coherent pipeline for three intended paper contributions:

1. A shared dynamics model conditioned on tool geometry, tool–gripper grasp transform, target-object geometry and fixture geometry/pose.
2. Geometry-aware learned-dynamics MPC for reorientation, repositioning and joint pose control, with feasible contact proposals and measured-state feedback.
3. Downstream tool and grasp selection: configurations specialized to a target-object category, and general-purpose configurations or selectors spanning categories.

The phase must operate on the largest usable existing tool/object library, not just the six-tool development matrix. It must compare with the strong previous controller, literature-based methods, bare-gripper manipulation and no-fixture conditions.

**User-required OURS components:**

- Rigid tool attachment at a selected grasp transform; no acquisition, in-hand slip or tool-drop prediction.
- Orientation-first optimization followed by full pose optimization for joint goals.
- `kin=true` and an explicitly configured, instrumented candidate pre-filter.
- Graph-guided play collection whose data actually enters the deployed learned model.
- All newly generated fixtures, in collection, development, evaluation and videos, have height above the table in **[0, 0.010] m**. Zero means fixture absent.

Integrate and assess the additional mechanisms below. Do not describe an unimplemented or inactive flag as part of OURS. If the graph-trained model loses to W32, retain the requested graph-trained OURS arm and report the loss alongside the stronger reference. Do not relabel W32-only a2rk as the complete requested method.

This document authorizes the executing agent to implement and run the phase. Its creation alone does not start the 12-hour experiment. Record an actual start timestamp and deadline when execution begins. Do not extend the deadline automatically.

## 1. Starting evidence and corrections

Read the current code/configuration before relying on historical prose:

- `docs/cross_effector_wm_3_5/REPORT_35.md`
- `docs/cross_effector_wm_3_5/RESULTS_35.md`
- `docs/cross_effector_wm_3_5/METHOD_35.md`
- `docs/cross_effector_wm_3_5/CONTROLLERS_35.json`
- `docs/cross_effector_wm_3_5/CATALOG_35.json`
- `docs/cross_effector_wm_3_5/MANIFEST_35_full.json`
- `docs/cross_effector_wm_3_5/SPLITS_35.json`
- `scripts/v35/{eval35,play35,select35,manifest35,catalog35}.py`
- `src/opportunistic_play/phase35/{env35,tip35}.py`
- `src/opportunistic_play/planning/{skill_mpc,mpc210,mpc33}.py`
- Phase 2.13/2.14 graph collection and `src/opportunistic_play/graph213/`.

Historical evidence to motivate experiments, not substitute for new comparisons:

| Finding | Evidence and implication |
|---|---|
| a2rk | 638/1,039 = 61.4% versus a1f 548/1,039 = 52.7%; post-hoc on an inspected core. Requires fresh-start confirmation. |
| Staging with screening held on | a2rk 104/339 versus a1k 72/339 on repose tasks. |
| tip35 | Frozen skill-first controller lost overall; bounded navigation recovered most of the loss but did not beat the baseline. |
| W35 | Better rigid-play prediction than W32, but pooled W35 and W32 both achieved 171/288 with the same development planner. |
| Graph collection | No demonstrated model/control advantage in Phase 3.5; teacher completed only 46/777 tipping branches. |
| Selection | Latest generated table: fixed wrench:g1 430/654, learned TG 359/654, random 352/654. Verify raw records if quoting. |
| Edge penalty | a3e reduced development object losses, but this was not an isolated safety-cost ablation against full a2rk across all 288 cells. Re-test with a matched parent. |

**Correct previous conversational descriptions:**

1. `a3e` uses `results/phase_3_2/wm/w32`. Its edge term is a **world-model rollout edge penalty**, not a W35-specific feature or evidence for a dual-W32/W35 system.
2. `kin=true` enables the filtering path, but `ws_guard` and `prerank` are separately gated. Inherited `_prerank` may call a primitive outcome/value model; it is not automatically a cheap geometry-only score. Audit constructor defaults and dependencies. New OURS should explicitly configure a deterministic geometry pre-score, or declare every additional learned model used.
3. Existing workspace/sweep filters contain `keep or cands` fallbacks. Log these and implement a safe, bounded alternative for the new strict-filter variant. Preserve legacy behavior in the historical reference.
4. The old edge term uses fixed end-position thresholds. Identify whether they represent the physical table, reachable workspace, or both; derive new safety distances from actual scene geometry and distinguish those meanings.
5. Phase 3.5 catalog reports 47 usable tool **instances**, 170 configurations and 36 target-object instances. These are not automatically 47 tool categories and 36 semantic object categories. Publish both counts.
6. New seeds do not make historically used assets unseen. Mark exposure to W32/W35, prior play, selector labels and prior tuning separately.

## 2. Hard environment contract: low fixtures and fixed attachment

### 2.1 Fixture height

Define `height_m` as total physical height **above the table surface**, not a half-extent or absolute world z coordinate.

For a yaw-only box resting on a table with height `z_table`:

```text
0 < height_m <= 0.010
half_z = height_m / 2
center_z = z_table + height_m / 2
```

- `height_m == 0`: remove the actor and represent an empty fixture set. Do not create a degenerate collision box.
- Every scene has zero or one passive fixture. No paired walls/channels/corners.
- For non-box geometry, verify transformed collision vertices: bottom at table level and maximum z no more than `z_table + 0.010`, within a declared numerical tolerance (target 0.1 mm). Check visual geometry as well.
- Use coverage at 0, 2, 5, 8 and 10 mm, plus continuous training heights in (0, 10] mm where numerically stable. Stratify results by height and by height/object-size ratio.
- A low wall footprint is a low rail/stop, not a tall wall. Update captions, metadata, observation features, collision assets and rendering consistently.
- Audit contact offsets, margins, timestep and collision thickness: these can dominate a 2 mm fixture. Probe measured contact onset before collecting data. Do not enlarge hidden collision geometry to obtain support.
- Preserve fixture footprint/pose distributions where possible. Re-run initial collision and stable-goal validation after changing height.
- All newly simulated baselines and counterfactual/oracle branches obey the same height cap. Old checkpoints may be used with their historical training exposure disclosed. Any historical raw data reused for W36 training must have verified heights <=10 mm; exclude unknown/high-fixture trajectories rather than editing their geometry labels.
- Low supports may fail to arrest sliding or may be climbed. Measure this; do not assume fixture contact implies a valid pivot.

### 2.2 Attachment and goals

- Use rigid-v2 attachment as the starting implementation, checking drift under impacts. Store declared and measured `T_GT`.
- Tool category/instance and grasp pose may vary between trials. Within a trial, the selected transform is fixed; no free regrasp or attachment change.
- Remove slip heads from decision costs or clamp relative increments at inference. Keep drift diagnostics for numerical integrity. Object loss remains a failure event; tool-drop probability is not a useful target here.
- Preserve tool–object, tool–table and tool–fixture contact physics.
- Preserve the repository's geometric exclusion of thin lying objects asked to stand upright. Report exclusions before any outcomes are observed. Do not remove hard but otherwise valid flat-object flips.
- Default task criteria: 30 degrees / 3 cm and three settled ticks, 600 control ticks at the verified control timestep. Read exact settling/safety conditions from the evaluator and freeze them for all arms.
- Reset-only state assignment and charged collection branches are allowed; no target-object teleportation during evaluation.

## 3. Large benchmark, splits and budgeted coverage

### 3.1 Catalog and scene construction

Reuse and revalidate the largest existing catalog; the expected starting point is 47 usable tool instances / 170 grasps and 36 target objects. Retain all geometrically usable entries, not just conventional tools. Prefer up to four distinct grasps per tool; report fewer when genuinely unavailable.

Publish a category taxonomy before training. Separate tool instance, tool category, target-object instance, target category, grasp family and grasp transform. A single-instance category cannot support an unseen-instance claim.

Create new versioned manifests; never overwrite Phase 3.5 files. Suggested sets:

| Set | Purpose and planned coverage |
|---|---|
| Smoke | 6 tools x 4 grasps x 6 development objects x {none, low fixture} = 288 cells, with positive heights spread across cells. |
| Broad development | Additional training/development assets beyond smoke; reachability, low-fixture contact and selection tuning. |
| CORE36 | Approximately 1,039 freshly generated trials patterned on the largest historical task suite; target at least its 20-tool / 36-object executed coverage. Extend balanced assignment to more catalog tools when feasible. |
| CATALOG36 | Balanced coverage of every usable tool instance and grasp family on fresh tasks; supplement CORE36 only where it does not already provide coverage. |
| CROSS_DEV36 | Matched task x configuration outcomes for training/calibrating selectors. |
| CROSS_TEST36 | Frozen, independent crossed panel for selection regret and actual configuration headroom. |
| FACTORIAL36 | Paired tool/bare x fixture/no-fixture comparisons on a broad subset of CORE36. |

Do not enumerate all 47 x 4 x 36 x height x goal combinations. Use a deterministic balanced incomplete design. Every scored selector must see the same allowed candidate set for a task. Full-catalog scoring is inexpensive compared with executing all configurations; distinguish candidate coverage from execution coverage.

### 3.2 Leakage prevention

- Split by task/start-state group **before** generating branches or outcomes. All counterfactuals, perturbed siblings and tool variants of a task remain in its split.
- Freeze train/development/test seeds and hashes before tuning. Do not rely only on a seed argument: confirm the object pose, goal and fixture actually change when generating a fresh task.
- Reserve tool categories or grasp families and target instances where possible; trace all legacy checkpoint exposure. Use labels such as `new-start`, `unseen-to-W36`, `seen-to-W32`, and `unseen-to-selector` accurately.
- Keep the 36-object historical breadth in the new-start test. Add identity-held-out strata where available; do not call the entire historical library unseen.
- Keep true test outcomes inaccessible to model selection until the controller, checkpoints and selectors are frozen. Any later changed method is explicitly post-hoc.
- No category-specific name rules in general OURS. Category-specialized selectors are explicitly separate arms; their category vocabulary comes only from training.

### 3.3 Initial workload targets

These are planning targets, not completed counts or permission to overrun:

- CORE36: full OURS and faithful W32-a2rk reference; queue both literature adaptations over the same large manifest after their gates pass.
- FACTORIAL36: 288 paired scene groups spanning all 36 objects and dozens of tool configurations; at least the two additional bare conditions, with tool runs reused when identical.
- CROSS_DEV36: start with 128 task groups x 8 configurations = 1,024 episodes, plus a separate balanced calibration group. Rotate configurations across the full train-eligible catalog and ensure within-tool multi-grasp comparisons.
- CROSS_TEST36: start with 64 task groups x 8 configurations = 512 episodes, spanning many object/tool categories; score all selectors by lookup on this identical candidate pool.
- Selection deployment: target 256 fresh tasks across all 36 objects, score the full eligible catalog, then execute selected configurations with the same frozen inner controller. Deduplicate truly identical task/config/controller runs.

Measure throughput in the first hour and estimate `(episodes x seconds_per_episode) / effective_workers`, including rendering, GPU memory and collection. Freeze the affordable counts before test outcomes. If over budget, reduce repeat seeds, optional mechanisms and auxiliary test lengths first. Preserve broad tool/object coverage, full main paired comparison, both selector regimes and meaningful literature/bare comparisons. If a full literature arm cannot finish, report its broad balanced prefix with pending counts; never call it a full-benchmark result.

## 4. OURS implementation

### 4.1 End-to-end interface

```text
Large catalog + fixed low-fixture task manifests
        |
Graph-guided play: coverage + bounded teacher + on-policy states
        |
W36-G dynamics training + paired configuration-outcome learning
        |
Given tool/grasp OR category-specialized/general-purpose selection
        |
Mount the chosen T_GT rigidly
        |
Orientation-first goal manager
        |
Geometry proposals -> explicit pre-filter -> up to 24 WM-scored candidates
        |
WM goal/time/risk score -> selected primitive
        |
Bounded navigation -> contact feedback when eligible -> settle/refine
        |
Measure state, update goal stage, and replan
```

Keep data collection, model prediction, candidate generation, filtering, scoring, execution and outer selection independently configurable. Online graph search is not implied by graph-guided collection; add graph skill-chain search only as a named optional experiment if the core is finished.

### 4.2 Goal staging — required

- For joint goals, Stage A has orientation only; Stage B has the full position + orientation goal.
- Enter B when measured orientation error <=0.8 of its tolerance; return to A above 1.5 tolerances. For 30-degree tolerance these are 24 and 45 degrees.
- Clear stale primitive intent when changing stage. Log transitions and remaining budget.
- One-part tasks bypass the stage machine. Do not silently replace Stage B with position-only control; that was the inconclusive a3p variant.
- After a verified face change, settle and recompute the remaining orientation error. A yaw-only refinement is permissible only while the requested support face is actually achieved; otherwise restore orientation control. Then return to the full goal, retaining orientation checks.

### 4.3 Candidate generation and feasibility — required

- Start from a2rk's geometry-aware generator, `arc_tip=true`, memory and bounded retry.
- Generate a pool with `candidates=24`, `kin_extra=232`; these are requested budgets, not a guarantee that 256 useful proposals exist.
- Explicitly enable and instrument `kin=true`, workspace checks and full-tool fixture sweeps. Document actual order of cheap pre-score, sweep and IK checks.
- Implement/declare the pre-score. If the inherited outcome/value pre-ranker is used, report its checkpoint, training data and contribution; do not conceal it inside “geometry screening.” A cheap geometry/twist/reachability score is the default new implementation.
- Walk contact and approach waypoints through IK; account for actual tool geometry and grasp offset. Check swept intervals, not merely endpoints where tunnelling is possible.
- When all candidates fail hard checks, use a bounded feasible retreat/hold and replan or stop. Do not restore rejected candidates silently. Include this as a measured change from the legacy baseline.
- Log proposals generated, rejection counts, feasible survivors, candidates scored, fallback use and latency. Test that the filters reject deliberately unreachable/colliding candidates.
- Keep collision screening phase-aware: avoid unintended tool–fixture collisions, but do not reject explicitly allowed contact in a validated lever/fulcrum primitive solely because it is contact. The intended contact pair and phase must be declared.

### 4.4 Dynamics and edge score

Use a model-independent scoring interface:

`J = goal_cost + lambda_time * duration + lambda_edge * edge_risk + declared_uncertainty_cost`.

- Keep score units/normalization and ensemble aggregation explicit.
- Begin with the existing W32 implementation as reference; W36-G is the graph-trained OURS candidate.
- Implement the edge penalty using actual table boundaries and predicted object footprint/COM, distinguishing falling off the table from leaving arm reach. Start with a small development sweep including zero.
- Test against the **same** a2rk/executor/model parent. Report success and object loss together.
- Do not claim the historical 46 -> 21 loss reduction isolates this cost or establishes a W35 advantage.
- Keep a shared-model comparison to separate predictor differences from planner changes. Do not deploy two models for different costs unless a separately measured ablation justifies the added complexity.

### 4.5 Contact feedback inside selected primitives

Use the selected primitive's approach trajectory. After measured contact, eligible arc/pivot primitives may switch to feedback execution:

1. Confirm tool–object contact with dwell/hysteresis.
2. Establish low-support contact when the primitive requests it; verify contact point location and geometric feasibility of a pivot.
3. Estimate the current support/pivot from measured contacts and object geometry. Re-estimate after slip or a changed support face.
4. Regulate normal contact force with bounded admittance; advance the arc using measured object rotation with a bounded lead.
5. Detect “high contact, no rotation,” sliding support and lost contact. Pause, recover briefly, or return to MPC.
6. Release only after a geometric balance/progress condition; settle and verify the support-face outcome and full task residual.

Use a local contact frame for normal force. If the simulator only exposes normal impulses, document conversion to force and do not invent tangential force measurements. Pivot-slip labels refer to object–support/tool–object relative motion; in-hand tool slip is out of scope.

Set global per-primitive navigation and total execution budgets. Candidate switches do not reset elapsed time. Start from the previous 110-tick navigation cap only as a development default, then freeze a budget compatible with a 600-tick episode. Cache failed pre-poses briefly and allow retry only after a meaningful state change. Limit contact recovery attempts and reserve time for refinement.

Teacher gate before relying on this executor for transition data: at least 20 matched repeated attempts across at least three training tool–object contexts and multiple seeds, with >=50% measured complete contact -> rotation -> release -> settled-change sequences overall. This is a proposed engineering gate, not a statistical claim or guaranteed outcome. Include failed attempts. If it fails, stop teacher-heavy oversampling, retain graph/on-policy coverage collection, and report teacher integration as unresolved.

### 4.6 Lever/wedge: bounded secondary development

Allow up to 60–90 minutes of implementation/probes after the core controller works. Use existing non-convex assets where possible.

- Validate actual thin-tool collision geometry with insertion and cavity probes; a render is insufficient.
- Apply the same repaired geometry to all compared methods and invalidate/re-run affected development records. Record asset hashes.
- Derive insertion eligibility from available gap, edge thickness, pose, friction assumptions and arm reach; no tool/object name switches.
- Execute approach -> insertion -> verified contact/support -> lift/rotate -> release/settle.
- Do not create a gap by teleporting, disabling collision, changing object geometry or raising fixture height above 10 mm. A geometrically unavailable insertion must be rejected.
- Promote only after repeatable measured support changes on development contexts. Otherwise keep the primitive disabled and document the failed gate without delaying the large evaluation.

## 5. Graph-guided play and W36

### 5.1 Collection policy

Reuse graph213 bins and Phase 2.13/2.14 continuation logic, extending node metadata with verified contact mode, support face, fixture gap and settledness. Distinguish `free`, `tool-contact`, `support-contact`, `sliding`, `pivoting`, `released/settled` using declared measurable tests.

Prefer under-visited useful nodes, uncertain success/failure boundaries and states visited by the current MPC. Retain an explicit uniform component to prevent collapse onto one easy tool/object or repeated failures. Initialize with the historical 0.8 guided / 0.2 random continuation mixture, then freeze any development changes.

When the teacher gate passes, collect matched perturbations in contact height, approach direction, force target, object pose and low-fixture gap/height. Seek pairs that distinguish sustained pivot from sliding, support establishment from obstruction, and settled face change from falling back. Pair groups remain within one split.

Charge every simulator tick: acquisition-free reset settling, all counterfactuals, teacher branches, rejected executed branches, retries and release tails. Log restores separately. Report useful transitions and repeated successes per 1,000 charged ticks and per tool/object, not only graph node counts.

### 5.2 Scale and controls

Spread new collection across dozens of training-eligible tool instances and a substantially broader object set than the six-object smoke matrix; target at least 24 tools and 18 objects where the frozen splits permit. Cycle multiple grasp families. Publish actual instance/category coverage. Held-out categories are never added to collection to meet a numeric target.

Two mandatory matched-budget arms:

- `U36`: uniform continuation, same feasible proposal/teacher/on-policy mixture as G36.
- `G36`: graph-guided continuation, same label mixture and contexts.

This isolates graph guidance. Add a coverage-only/no-teacher arm only if budget permits; do not attribute a multi-change U-versus-GB comparison entirely to graph guidance.

Start with a measured affordable budget around 200k charged ticks per arm, balanced across contexts. Include bare-gripper contexts for the learned bare baseline and charge/report them in both arms. Reduce uniform repeat density before reducing tool/object breadth. Record any unequal realized budgets and provide a matched-prefix model comparison.

### 5.3 Training and checkpoint selection

- Use the existing compatible GeomWM31/32 architecture first; train `W36-U` and `W36-G` with identical capacity, optimizer budget, splitting and normalization.
- Primary clean comparison: train from scratch on the respective new low-fixture data, including any identically shared, eligible historical data. All branches of a scene stay in one data split.
- Optional `W32 -> W36-G` fine-tune for performance; match it with a U fine-tune if making a graph-effect claim. Disclose old W32 high-fixture/physical-grasp exposure. Do not mix scratch and fine-tuned checkpoints in a purported data-policy-only ablation.
- Preserve non-motion examples and ordinary pushing. Any mode-transition weighting is explicit and identical across matched data arms.
- Graph-trained checkpoint selection uses development prediction **and control/ranking** results. OURS must actually load its chosen graph-trained checkpoint; assert its hash at runtime.
- Assess W32, available W35, W36-U and W36-G on the same held-out low-fixture trajectories and fixed candidate sets. Include no-motion, contact-conditioned errors, multi-step errors, transition recall, calibration and ranking regret.
- Use 5/10/20-tick horizons where supported; avoid assuming the historical 10-tick metric is the controller's full horizon.
- No automatic model promotion from lower average prediction error alone. Keep W32-a2rk as a strong reference even if OURS loses.

## 6. Dynamics for category-specific and general-purpose selection

### 6.1 Define the different claims

Here “category-specific” means specialized to the **target-object category**. Report tool category, tool instance and grasp separately.

1. **Universal fixed configuration:** one tool–grasp for all task categories, chosen on development data only.
2. **Category-fixed configuration:** one tool–grasp per target category, fit only on training/development examples of that category.
3. **Category-specialized task selector:** uses current goal/state within a known target category; compare a regularized category head with a shared model. If too few examples exist, report insufficient support rather than fit a memorizing per-instance policy.
4. **General-purpose task selector:** one shared geometry-conditioned selector across categories, including declared held-out categories where exposure permits.

Distinguish selecting a universal tool from selecting a new tool for each task. On unseen target categories, a category-fixed/specialized baseline has a declared shared fallback and separately reported coverage; it cannot learn from test outcomes.

### 6.2 Crossed outcome data

- For each identical scene/start/goal, execute several tool–grasp configurations under the **same frozen inner controller**. Balance between-tool alternatives and multiple grasps within a tool.
- Freeze the inner controller before collecting the final selector labels. Early pilot-controller labels are archived or tagged; refresh the main labeled panel under the final controller rather than silently mixing policies.
- Store complete episode success, object loss, success time, terminal pose error, mode-transition outcomes, and timeouts. Treat time-to-success as censored for failures; do not regress failures as if they succeeded at the timeout.
- Train/validate/test by task group and, for claimed category transfer, by category. No row-wise split that puts the same task under different tools in both train and test.
- Historical physical/high-fixture outcomes do not count as matched labels for the new rigid/low-fixture controller.

### 6.3 Explicit dynamics dependence

Implement three comparable scores, with the same allowed candidates and labeled-data budget:

- `SEL-WM`: aggregate predicted goal progress, settled residual, support-transition evidence, edge risk and uncertainty over a bounded set of feasible primitive rollouts. Use the same candidate budget per configuration. Normalize progress against the current goal, not across unrelated tasks.
- `SEL-GEO`: geometry/task-only outcome ranker; it never sees WM rollout features.
- `SEL-WM+OUTCOME`: pairwise ranker using the same geometry features plus WM rollout summaries to predict full-controller configuration value. Fit only comparisons within the same task, balance categories, and include calibrated success/object-loss heads if data permits.

A possible development score is `P(success) - lambda_loss*P(object_loss) - lambda_time*expected_cost - lambda_uncertainty*uncertainty`. Freeze definitions and weights before test. Do not use tool-drop prediction under rigid attachment.

WM-dependent features must improve against `SEL-GEO` before claiming that dynamics helps selection. Include feature removal/shuffling as an offline diagnostic, and keep `SEL-WM` visible even if it loses. A geometry-only selector trained on episode outcomes is not evidence for dynamics-based selection.

Score all feasible catalog configurations where affordable. If screening is necessary, freeze a geometry-only shortlist, expose it identically to all learned selectors, log exclusions and report top-k shortlist recall on CROSS_TEST36. Do not quietly restrict to the six smoke tools. Selection chooses before interaction and may not simulate counterfactual test outcomes or probe alternative tools for free.

### 6.4 Selection comparisons

On CROSS_TEST36 evaluate universal-fixed, category-fixed, category-specialized, general shared WM, general WM+outcome, geometry-only, random and a finite-candidate hindsight oracle. The oracle is diagnostic only; it is not the global best tool and uses test outcomes explicitly.

On deployment tasks execute the primary chosen selector plus universal-fixed, category-fixed, geometry-only, WM-only and random as affordable; publish common paired denominators. Also retain historical `042_adjustable_wrench:g1` as a reference, but reselect a fresh universal-fixed baseline from the new development data rather than assume it stays best at 0–10 mm.

For tool-only / grasp-only / joint selection, define what is held fixed. Grasp-only varies within a given tool; tool-only uses a predeclared reference grasp per tool; joint varies both. Use the crossed panel for this decomposition before spending extra deployment rollouts.

Report success, macro success by target category, within-task ranking AUC, configuration regret to the finite hindsight oracle, top-k recall, candidate diversity, latency and category sample counts. Report uninformative tasks where every configuration succeeds or every configuration fails. Do not use global task-level AUC as evidence for configuration ranking.

Fixture layout is held fixed for the primary selection claim. If time remains, add a separately labeled low-fixture choice experiment over the same allowed 0–10 mm layouts and charge its search. Do not claim joint fixture co-optimization from the primary tool–grasp suite.

## 7. Related papers and baseline implementations

Read the linked method sections and available author code before implementation. Create `BASELINES_36.md` with paper/version, code URL/commit, reused equations, observations, training data, compute budget and deviations. The following are proposed adaptations to this benchmark, not claims of reproducing published results.

### B1 — PDDM optimizer adaptation (required attempt)

Nagabandi, Konolige, Levine and Kumar, **Deep Dynamics Models for Learning Dexterous Manipulation**, CoRL 2019 / PMLR 2020. [Paper and metadata](https://proceedings.mlr.press/v100/nagabandi20a.html), [PDF](https://proceedings.mlr.press/v100/nagabandi20a/nagabandi20a.pdf).

The paper combines ensemble dynamics with MPC using temporally filtered action samples and reward-weighted trajectory refinement. Implement that optimizer over this robot's bounded delta-pose actions with the same state access, dynamics checkpoint, task cost and safety limits as OURS. Replan from measurements; permit warm-starting. Match model-transition evaluations and also report wall time. Preserve smoothing and weighted refinement; plain random shooting is not PDDM. Changing embodiment, observations, model and training makes this a **PDDM optimizer adaptation**, not a full reproduction. If seeded with our geometric primitives, label that additional hybrid separately.

### B2 — kPAM 2.0 inspired oriented-contact feedback (required attempt)

Gao and Tedrake, **kPAM 2.0: Feedback Control for Category-Level Robotic Manipulation**, 2021. [Paper](https://arxiv.org/abs/2102.06279), [PDF](https://arxiv.org/pdf/2102.06279), [author project](https://sites.google.com/view/kpam2/).

The paper uses oriented keypoints and object-centric motion/force commands. Implement a baseline using geometry-derived tool contact frames and target support/contact frames, grasp-transform compensation and local velocity/force feedback, without WM lookahead. Share feasible approach generation and safety limits. Tune on development goals only. Clearly label geometry-derived privileged keypoints and the adaptation from insertion/wiping to pushing/pivoting. This is **kPAM-inspired contact-frame feedback**, not reproduced perception or task policies. Report broad task performance and applicable-task performance; do not count unimplemented tasks as measured failures of the published method.

### B3 — Energy-informed robustness guidance (optional, closest selection reference)

Dong, Zhang, Calinon and Pokorny, **Robustness-Aware Tool Selection and Manipulation Planning with Learned Energy-Informed Guidance**. [Author-hosted paper](https://yifeidong0.github.io/assets/pdf/Robustness_aware_tool_selection_and_use.pdf). Verify publication metadata before citing a venue/year.

The method selects a tool/keyframe using learned robustness based on minimum escape energy, then optimizes a trajectory; it also studies partial caging clearance. Its reported tasks and small tool sets differ from this benchmark. Attempt a selection baseline only if the actual robustness estimator or author implementation is available and its domain applies. A random perturbation-success score or a hand-written lever-arm score is not minimum escape energy. Otherwise document it as related work, with any generic robustness heuristic named independently. Do not spend the main evaluation budget rebuilding an entire escape-path labeling pipeline.

### Comparison integrity

- Aim to run B1 and B2 on the same large CORE36 as OURS and a2rk, starting their development implementations early.
- Give all arms identical measured-state access; state explicitly that evaluation bypasses perception. Native vision tasks in the papers are not reproduced.
- Match robot/environment/success/time budgets and disclose data, action-space and planning-compute differences. Report performance versus planning time when equal-compute and equal-step-budget conditions differ.
- Evaluate optimizer correctness on a simple reachable case and contact feedback on a reachable contact case before large runs. A broken port is not a meaningful baseline.
- If a baseline cannot be validated by the integration cutoff, retain a documented blocked attempt and substitute an explicitly named generic sampling-MPC or analytic-feedback baseline. Do not keep the paper's name for the substitute or claim the literature comparison completed.

## 8. Bare gripper and fixture ablations

Primary bare baseline: the same robot with **no held actor**, its real finger/palm collision geometry, and a fixed closed jaw used as a non-prehensile pusher. Never emulate a tool by leaving invisible tool collisions in the scene.

- Represent the bare effector explicitly, with geometry and an attachment-free state path. Train/adapt its WM from declared bare interaction data; do not feed a wrench descriptor or assume W32 knows bare contacts.
- Add bare-gripper contexts to the matched collection budget and report them. An analytic contact-feedback bare baseline can provide a useful model-independent check.
- Match object/goal/fixture, robot initial configuration where valid, task budget and contact/safety rules. Report reachability and invalid-start differences.
- If opening/closing or grasp-and-lift is allowed, report it as a separate stronger `bare-grasping` condition with its extra capabilities; do not pool it with non-prehensile bare pushing.

Required 2 x 2 comparison:

| Effector | No fixture | One low fixture |
|---|---|---|
| Held tool, same declared configuration | yes | yes |
| Bare closed gripper | yes | yes |

Use paired object starts/goals and the same nominal fixture footprint for the positive condition. Keep tool/grasp fixed when attributing a fixture effect; selector reoptimization under fixture removal is a separate system-level experiment. The table remains present in the no-fixture condition, so this does not remove all environmental support.

Report the difference-of-differences interaction `(tool+fixture - tool+none) - (bare+fixture - bare+none)`, with paired uncertainty. A positive aggregate fixture effect alone does not establish pivot use; require measured contact-mode evidence. Report fixture-assisted wins and fixture-induced losses, including climbing the 10 mm stop.

## 9. Ablations, hypotheses and reporting rules

Freeze a short statistical plan before the untouched runs. Primary contrasts:

1. OURS versus faithful W32-a2rk on CORE36, under identical new low-fixture scenes and collision assets.
2. General WM+outcome selector versus the fresh universal-fixed selector on matched deployment tasks.
3. Category-specialized versus universal-fixed on supported target categories; shared-general versus specialized also reported.

Report success-count differences, paired confidence intervals and exact McNemar where appropriate; use Holm correction for the predeclared primary family. For repeated tasks/configurations, bootstrap by task group; include object/category macro summaries and clustered intervals where support permits. Do not use p=0.000; write p<0.001. An underpowered/null result is not proof of equivalence.

Mandatory focused ablations, primarily on broad development and a predeclared broad test subset:

| Change | What it tests |
|---|---|
| G36 -> U36, identical architecture/training | Incremental value of graph-guided collection |
| W36-G -> W32, identical new planner | Model contribution versus planner changes |
| Remove goal staging | Joint-goal decomposition |
| Disable added pre-filter features | Candidate feasibility contribution; log which checks actually changed |
| Edge risk zero | Safety gain without hiding success tradeoffs |
| Contact feedback off, same approaches/proposals | Execution feedback contribution |
| WM ranking -> random feasible ranking | Necessity of learned action ranking |
| Selector WM features removed | Necessity of dynamics for configuration selection |

Conditioning tests: remove tool geometry, grasp-transform information or fixture information using matched retraining when affordable. Do not remove only one redundant feature while equivalent tool geometry in the gripper frame still reveals the grasp. Inference shuffling/masking alone is a sensitivity diagnostic, not a trained ablation. Preserve physical scene inputs to the safety filter when ablating the learned predictor.

Report overall and per-task success; object loss; invalid starts; reachability; contact establishment; sustained pivot; support-face change; final pose residual; force-limit interventions; mean/median decision latency; charged ticks; tool/object/category/grasp coverage; and failure reasons. Keep all issued task failures in the main end-to-end denominator, with clearly separated valid-start analyses. Infrastructure failures are rerun or pending, not silently scored as manipulation failures.

Benchmark changes prevent direct subtraction from old 61.4% or old wrench 65.7%. Re-run references in the new environment. No 65%/80% target authorizes exclusions, friction edits or test tuning.

## 10. Twelve-hour schedule and decision gates

Use actual elapsed wall time. Keep a resource-safe queue and a per-arm completion forecast.

| Time | Required work and decision |
|---|---|
| 0:00–0:45 | Inspect repo/resources/jobs; create phase ledger; audit low-fixture geometry, attachment and runtime flags; freeze category mapping, split/manifest generation rules and initial workload estimate. |
| 0:45–2:15 | Implement core OURS plumbing, bounded contact executor and bare adapter; validate B1/B2 adapters; run smoke/probes; start balanced U/G collection and fresh reference jobs on immutable code. |
| 2:15–3:30 | Complete bounded teacher/lever probes; train matched W36 models as data becomes available; evaluate candidate ranking and core development comparisons. Stop new major mechanisms by 3:30. |
| 3:30–4:00 | Freeze inner controller, collision assets and candidate model checkpoints from development evidence. Start CORE36 OURS/reference/literature queues and final-controller crossed selection labels. |
| 4:00–5:30 | Finish matched data/model diagnostics; fit selectors on crossed training labels, tune only on calibration tasks; freeze selectors no later than 5:30. Complete broad model/executor ablations as resources permit. |
| 5:30–10:15 | Run large paired control, selection and factorial suites; analyze frozen methods without tuning them. Render counted representative episodes at low priority as they finish. |
| 10:15–11:15 | Finish priority paired cells; reconcile denominators/hashes; generate tables, failures, ranking diagnostics and 3x3 videos. Avoid launching new long runs. |
| 11:15–12:00 | QA report/artifact, save all checkpoints and resume commands, stop this phase's queues by the deadline, hand off final/partial/pending status. |

Phases may overlap through guarded processes on immutable snapshots. Parallel processes are not authorization to exceed resource limits or terminate unrelated user jobs. Protect the machine's existing free-memory policy; inspect current guard settings rather than copying old worker counts.

Priority if throughput is lower than expected:

1. Height/attachment/split integrity and frozen OURS versus a2rk on the large core.
2. Actual graph-data-trained model and matched U/G diagnostic.
3. Broad crossed selection evidence, category-specific/general-purpose comparisons, and bare/fixture factorial.
4. Validated B1/B2 broad comparisons, scheduled early; report partial coverage if necessary.
5. Optional lever expansion, extra heads, deep graph search and B3.

Reserve the final 90 minutes for verification and delivery. Do not use all 12 hours for development and leave the central comparisons unrun. Log deferred mechanisms explicitly; continue useful in-scope work if one optional component is blocked.

## 11. Reproducibility and acceptance checks

At execution start create/update, rather than scattering status across unrelated files:

```text
docs/cross_effector_wm_3_6/
  CLAUDE_INSTRUCTIONS_36.md   # this instruction, preserve it
  PLAN_36.md                 # actual start/deadline, hypotheses, frozen workloads
  METHOD_36.md               # actual active pipeline, observations, flags, weights
  BASELINES_36.md            # paper adapters, sources, fidelity and limitations
  CATALOG_36.json
  SPLITS_36.json
  MANIFEST_36_*.json
  CONTROLLERS_36.json
  SELECTIONS_FREEZE_36.json
  RUN_LOG_36.md
  RESULTS_36.md
  FAILURES_36.md
  REPORT_36.md
  HANDOFF_36.md
results/phase_3_6/           # data, checkpoints, per-episode records, analysis, videos
interesting_results/306/   # native-resolution qualitative copies
```

Use dedicated versioned scripts/configs where needed and preserve old phase behavior. Existing user changes must remain intact. Do not start the new code in older running jobs.

Minimal acceptance tests before expensive runs:

- Fixture top/bottom and zero-height absence for all shape paths; no legacy tall fixture fallback.
- T_GT frame consistency, impact drift, geometry descriptor and actual collision agreement.
- Stage thresholds, hysteresis, stale-intent clearing and single-goal equivalence.
- kin/sweep/workspace/pre-score counters active; intentionally bad candidate rejected; no unsafe all-rejected fallback.
- Edge cost responds to approach to the real table edge, and is neutral well inside the safe region.
- Contact feedback on/off uses identical initial approach; force units and contact pairs are correct; timers remain cumulative.
- New model hash appears in OURS records and WM perturbation changes a suitable controlled ranking case.
- Selector split contains no task/sibling leakage; test labels unavailable during fitting; whole episodes use a fixed selected configuration.
- Bare condition has no attached hidden actor and uses the actual finger/palm collision geometry.
- Kill/resume smoke test: completed results persist, interrupted work resumes, no duplicate counting.

Save outputs atomically to persistent disk. Snapshot source/config/checkpoint hashes before launching arms. Queue `.done` markers are not the source of truth; regenerate pending work from validated result files. Checkpoint training with optimizer state and random seeds. Write an exact tested resume command in HANDOFF early, and update method/results/handoff at least hourly.

## 12. Artifacts and final answers

Produce a paper-style local artifact and detailed Markdown report. Use the repository's approved publishing workflow only if already authorized; preparing this phase does not authorize arbitrary new external publication or credential changes.

- Main 3x3 mosaic across many tools, grasps, objects and heights; distinct logged episodes, successes followed by failures, honest train/test exposure labels.
- Matched OURS/a2rk/literature comparison clips and tool/bare x fixture/no-fixture clips.
- Contact-mode evidence: pivot success, support slip, low-fixture climbing, contact recovery, failed insertion and post-tip refinement.
- Tool-selection examples showing the candidate pool, selected configuration and measured outcome; no simulated outcome information fed back into the test selector.
- Native resolution, original simulation speed (1.0x), synchronized white separators, no blank/repeated placeholder panels, readable method/goal/current state/height/force labels, per-video QA.
- Produce the repository's clean/annotated 2x3 overview when the verified pool and time budget permit; prioritize the main 3x3 and quantitative comparisons.

The final report must answer:

1. What exactly is OURS, including which data and checkpoint it uses?
2. Does it improve over frozen a2rk on fresh low-fixture tasks, and by which mechanism?
3. Does graph collection improve transition coverage, prediction, candidate ranking or task success at matched budget?
4. Do WM features improve within-task tool–grasp ranking beyond geometry and category priors?
5. Which is best: universal configuration, category-fixed, category-specialized selector or general shared selector? What is uncertain?
6. How do bare gripper and low fixtures change success on paired tasks?
7. Which paper adaptations ran, how faithful are they, and what large-benchmark coverage did they achieve?
8. Which failures remain, what is complete/partial/deferred, and how does the next agent resume?

Do not infer expected success rates from this plan. The deliverable is a reproducible result, including negative results, for the three intended contributions within the 12-hour budget.
