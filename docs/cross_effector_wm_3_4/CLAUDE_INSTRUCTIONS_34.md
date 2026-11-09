# Phase 3.4 — World-model-guided tool, grasp, and fixture selection

Status: execution instructions; experiments have not been run for this phase.
Prepared: 2026-11-09.
Budget: **12 hours of wall-clock time from the start of Claude's execution session**, including implementation, experiments, analysis, and artifacts. Record the start time and absolute deadline immediately. Preparing or reading this handoff does not imply that experiments have already started.

## 1. Assignment and central research idea

Execute Phase 3.4 in this repository. Implement, evaluate, and explain how the learned interaction dynamics model can select the tool, its grasp pose, and/or an environmental fixture for object reorientation, repositioning, and joint position–orientation manipulation. Decompose the decisions and report their separate and combined effects. Study both object-category-specific configurations and a shared selector operating across objects. Use the full budget productively, prioritizing decisive experiments over numerous underpowered variants.

The central idea is:

> Learn a dynamics model of contact-rich interactions among a grasped tool, a target object, and environmental supports. Condition predictions on their geometry and state, including the realized tool pose within the gripper. Use these predictions to select manipulation resources for a particular object category or for varied objects and goals. Evaluate whether tool choice, grasp choice, and environmental support contribute independently or through their interaction.

The intended contribution is a demonstrated downstream use of learned dynamics for configuration selection. A new network architecture is not required. Numerical success targets are not permission to change physics, remove difficult outcomes, or tune on the test set. A well-supported negative result is a valid outcome.

Proceed autonomously on ordinary implementation, debugging, guarded execution, analysis, and local artifact generation within this assignment. Resolve routine details from the repository and evidence. Record substantive deviations and their reasons. Do not launch an exhaustive full-catalog experiment before measuring runtime and memory.

## 2. Read first and establish the actual starting point

Read the current `CLAUDE.md`, any applicable `AGENTS.md`, repository orientation, and relevant source/configuration files. Inspect the branch, dirty changes, active jobs, available CPU/GPU memory, disk space, and the current guarded queue mechanism. Preserve unrelated work and historical results. Historical reports are context, not proof of current job status.

Starting references, to verify before using:

- `docs/cross_effector_wm_3_3/REPORT_33.md`
- `docs/cross_effector_wm_3_3/REPORT_33_R2.md`
- `docs/cross_effector_wm_3_3/RESULTS_33.md`
- `docs/cross_effector_wm_3_3/CONTROLLERS_33.json`
- `docs/cross_effector_wm_3_3/HANDOFF_33.md`
- `docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json`
- `docs/cross_effector_wm_3_1/METHOD_31.md`
- `src/opportunistic_play/models/wm31.py` and `wm28.py`
- `src/opportunistic_play/planning/mpc210.py`, `mpc28.py`, and the actual active execution code
- `src/opportunistic_play/grasps32/proposals.py`
- `scripts/v33/eval33.py` and `scripts/v33/bench01_33.py`

Carry forward these distinctions:

1. The current world model uses geometry and the realized grasp transform. Category labels guide grasp proposals; do not claim an explicit learned category embedding unless the implementation contains one. Tool identifiers used to retrieve geometry tables are not automatically semantic model inputs.
2. The Phase 3.3 `arc_tip` correction rotates the tool contact point about the support pivot while preserving its TCP offset. Keep this correction in every relevant comparison.
3. Start with the arc-corrected `a1` controller and W32 as the reference. W33c is an optional controlled checkpoint comparison: Phase 3.3 did not establish that cleaned-data retraining improves performance.
4. The existing evaluator already refreshes the realized tool-to-gripper transform from measurements. Do not present this as a new Phase 3.4 mechanism.
5. The current model does not explicitly predict a calibrated probability of tool retention. Predicted relative motion is a slip proxy.
6. Current evidence is simulated, with known geometry and simulator-derived state measurements. Do not imply a demonstrated perception pipeline or real-robot transfer.
7. The previous generic pipeline summary is not authoritative about active costs. Audit actual code paths: force reflexes, safety stops, predicted costs, feasibility filters, and inactive options must be described separately.

## 3. Define the decision problem and scope

Let a task be `z = (object geometry, initial object state, goal, workspace, available resources)`. Let a configuration be `c = (t, g, f)`, where:

- `t` is a tool instance, with a separately recorded tool category;
- `g = T_GT` is its grasp transform, with the frame convention verified in code;
- `f` is a fixture geometry and placement, or no fixture.

The outer selector chooses the configuration; a common inner controller executes the task. The quantity of interest is the probability of acquisition, transport, sustained task completion, and tool retention under that controller. Report estimated planning utility as a score unless separately calibrated as a probability.

### Physical scope

- Select the configuration once before manipulation. Online tool switching, regrasping, and robot-driven fixture relocation are extensions, not requirements of this phase.
- Tools remain dynamic bodies held through gripper contact and friction. No welded attachment in the main method.
- Evaluation scenes contain **zero or one fixture**, following the current repository standard.
- Retain the geometric exclusion of thin-box-upright goals from Phase 3.3; declare exclusions before outcomes and report their count.
- Begin with a finite catalog of admissible fixture geometries and placements. The fixture is installed before manipulation; label installation as external setup unless actually executed by the robot. Report setup assumptions and costs separately.
- Fixture setup must preserve the requested object start and goal, avoid initial penetrations, and not create success through an uncharged object relocation. Geometry-based admissibility is evaluated before outcomes.
- If testing use of an existing fixture, charge the motions needed to reach it or move the object to it. Distinguish this from selecting a fixture installed before the episode.
- General selection must use geometry, state, goals, and declared screening information. Name/category lookup policies are permitted only as explicitly identified baselines or specialization regimes.

### Selection regimes

Evaluate these in order of priority:

1. **Universal fixed configuration:** one configuration chosen on development tasks and used for all test tasks.
2. **Object-specific/category-specific fixed configuration:** one configuration per object or category, chosen on development tasks. With one mesh per category, call the result object-specific and state the limitation.
3. **Shared task-conditioned selector:** one model and decision rule selecting from current geometry, start, and goal across objects.
4. **Category-and-task-specific fixed configuration:** optional intermediate baseline if sufficient development data exist.
5. **Transfer to genuinely unseen object categories:** conditional on verified training exclusions and sufficient time for a meaningful test.

Category-specific configuration selection can use a shared dynamics model: average predicted utility over development tasks from that category, freeze the configuration, then evaluate new tasks. Training one world model per category is a separate experiment and is not required.

## 4. Core experimental decomposition

Freeze the reference configuration rule, candidate catalog, and task manifests before test evaluation. Compare the following on the same task scenes:

| Arm | Tool | Grasp | Fixture |
|---|---|---|---|
| Fixed | Fixed | Fixed | Fixed |
| T | Selected | Reference grasp for each tool | Fixed |
| G | Fixed | Selected | Fixed |
| F | Fixed | Fixed | Selected |
| TG | Selected | Selected | Fixed |
| TF | Selected | Reference grasp for each tool | Selected |
| GF | Fixed | Selected | Selected |
| TGF | Selected | Selected | Selected |

Define a valid reference grasp for each tool using a development-time rule; the same numerical transform is not meaningful across different tool shapes. Fix the reference tool, grasp, and fixture using development data or a declared screening rule. Include the no-fixture option.

Use nested, explicitly enumerated candidate sets so a larger arm contains its corresponding restricted choices. Record configurations removed by physical admissibility checks. If a task offers no genuine choice for an arm, record that fact rather than silently dropping it.

Report individual gains and interactions. For example, `I_TG = S_TG - S_T - S_G + S_Fixed`; interpret this as an interaction for the declared reference and catalog, not a universal property. Use uncertainty intervals and label secondary interactions exploratory where power is limited.

If affordable, compare joint search with sequential tool → grasp → fixture selection at matched total compute. Do not assume joint optimization is better.

### Hypotheses and decision rules

- H1: shared task-conditioned WM selection improves end-to-end success over the development-selected universal fixed configuration.
- H2: WM selection improves over a geometry/screening-based selector with comparable resources.
- H3: joint selection yields benefits beyond isolated choices, particularly when tool reach, retention, and support geometry interact.
- H4: category-specific configurations and instance-conditioned selection have different benefits across task families and object geometries.
- H5, conditional: the selector retains useful ranking ability on genuinely unseen categories or held-out combinations.

Predeclare the primary comparison and metric in `PLAN_34.md`. If both H1 and H2 are confirmatory, specify a multiple-comparison procedure before testing. Report effect sizes and intervals; non-significance is not evidence of equivalence. Do not reinterpret an interval containing zero as a confirmed gain.

## 5. Implement a comparable outer selection score

The current planner includes terms normalized within an action pool. **Do not compare raw independently normalized MPC costs between tools or configurations.** Use a common outer score with fixed physical scales or development-fitted normalization frozen before test evaluation.

A starting form is:

```text
J(z, c) = ensemble risk aggregation of
          [goal-and-hold loss + weighted slip proxy + predicted safety losses]
          + acquisition cost + execution-time cost + fixture-setup cost
```

Requirements:

- Normalize orientation and position errors by the declared task tolerances. Preserve separate success conditions for joint goals.
- Evaluate persistence at the goal, including settling/release behavior when modeled. A transient best frame is not sustained success.
- Put slip, time, and setup penalties on shared scales across configurations. Report actual score components and units.
- Use a bounded, common action-search budget per configuration in the diagnostic; additionally report a fixed-total-compute comparison for broader catalogs.
- Balance grasp counts or explicitly control their effect. A tool with more candidates has more chances to exploit prediction error.
- Before acquisition, use the requested transform and a grasp uncertainty estimate from independent screening. Never read test-execution realized transforms for unselected candidates.
- After acquisition, initialize execution from the measured realized grasp. Log requested-to-realized deviation and its effect on prediction quality.
- Keep acquisition reliability estimation separate from manipulation dynamics. Screening failures and retries must be accounted for, not hidden behind manipulation-only rates.
- Log ensemble disagreement as uncertainty information; do not assume it is calibrated out of distribution.
- Do not physically probe all candidate configurations during deployed selection without charging the probes. Exhaustive simulator outcomes are reserved for a labeled diagnostic oracle.

Start with a single-primitive evaluator using current candidate generation. If diagnostics indicate that useful fixtures require preparation, compare it with bounded two-primitive evaluation, such as approach-support then tip. Use the same outer evaluator for every configuration in a given comparison.

Keep selection and execution consistent: evaluate the actual frozen execution policy where feasible; if scoring an optimized first primitive, execute that primitive and then use the shared controller. Document any approximation between imagined execution and actual feedback execution.

Do not combine selection with a broad controller rewrite. Any necessary correctness fix must be regression-tested and applied to all compared arms. A new contact controller requires a separately identified matched comparison.

Suggested interfaces, adapting names to current architecture:

```text
ConfigurationCatalog: enumerate tool, grasp, and fixture choices + provenance
TaskManifest: common object/start/goal, split, seed, admissibility rules
ConfigurationEvaluator: WM utility, uncertainty, component costs, compute count
Selector: fixed / category-fixed / geometry / random / WM / diagnostic oracle
Executor: acquire selected tool, measure grasp, execute frozen manipulation policy
Recorder: persist scores, selected choice, outcomes, failure causes, timing
```

## 6. Pilot, baselines, and interpretation

### Crossed diagnostic pilot

Construct a compact development-only task–configuration matrix. For each task, run every configuration in a small balanced catalog under the same controller and time budget. Include reposition, yaw reorientation, support-face reorientation, and joint pose tasks. Keep challenging face tasks visible, subject to the existing exclusions.

Choose pilot size from measured throughput. An illustrative catalog of 6 tools × 3 grasps × 3 fixture configurations has 54 configurations; 48 scenes × 54 configurations × 3 seeds is **7,776 episodes**, not a cheap smoke test. Do not launch that size automatically. Use a smaller diagnostic first, then scale the dimension that is informative.

The pilot must distinguish:

1. **Selection opportunity:** configurations solve different tasks and outperform one fixed configuration in hindsight.
2. **Ranking quality:** WM scores identify configurations that succeed under the frozen executor.
3. **Execution ceiling:** all tested configurations fail on the same tasks.

Use repeated seeds where feasible. A configuration oracle chosen and scored on the same noisy runs is an optimistic hindsight bound. Label it accordingly or choose on one seed set and evaluate on another. Never train or tune on the untouched test outcome matrix.

Proceed to the larger comparison when integrity checks pass and the pilot is informative. If the pilot finds little selection opportunity, quantify that result on an independent set. If opportunity is large but WM ranking is poor, investigate score comparability, acquisition mismatch, missing action coverage, and horizon before adding model capacity.

### Baseline priority

Required or highest priority:

- Uniform random feasible selection with balanced tool sampling and recorded seed.
- Universal fixed configuration selected on development data.
- Object/category-specific fixed configuration selected on development data.
- Geometry/screening-based selector using reach, clearance, contact leverage, exposure, and grasp screening information; no test outcomes.
- WM task-conditioned selector and the eight restricted-choice arms.
- Hindsight oracle on the crossed diagnostic only.

Conditional on runtime:

- Empirical outcome-based selector trained on development data, with its extra supervision disclosed.
- Single-primitive versus bounded sequence evaluation.
- Sequential versus joint configuration search.
- Constant-relative-tool-pose prediction and fixture-conditioning ablations.
- W32 versus W33c under otherwise identical selection and execution.

Architecture ablations require matched retraining; inference-time masking is a different intervention and must be labeled as such. Prioritize a few complete comparisons over many partial variants.

## 7. Data, splits, and fair execution

- Use new task manifests with explicit train/development/test roles. Split by the entity needed for the claim: episode, scene, mesh instance, object category, tool category, or grasp family.
- Phase 3.2/3.3 objects already used for model training cannot establish unseen-object-category transfer with W32. New scenes on those objects establish task generalization only.
- For genuine category transfer, verify exclusion from WM trajectories, selector fitting, calibration, configuration tuning, and task-outcome labels. Prefer existing untouched categories if available; otherwise use a separately trained excluded-category model only if runtime permits.
- Declare geometry access and tool grasp screening separately from dynamics training. Screening a held-out tool is not zero-contact access to that tool.
- If adding data, collect overlapping tool–object–fixture interactions. Avoid a dataset in which tool identity is confounded with a particular object or environment. Keep training budgets explicit and freeze the final checkpoint before test runs.
- Match initial object state, goal, available resources, and execution seeds across selectors. Different tools require separate acquisition states; do not pretend they share an identical post-transport robot state.
- Determine scene eligibility independently of the chosen configuration. Count configuration-caused drift, acquisition failure, and transport failure in end-to-end outcomes.
- Geometric infeasibility can remove a candidate before selection, but cannot remove an unfavorable observed outcome afterward.
- Equalize execution budgets and account separately for selection compute, acquisition, and external setup. Define exactly what starts and ends each clock.
- A fixed resource-selection baseline still uses the same learned inner MPC. This comparison measures the added value of selection. Random or heuristic action ranking is an additional downstream-controller ablation, not a substitute for that baseline.

## 8. Metrics, statistics, and expected result tables

Primary metric:

```text
end-to-end success = completed tasks with sustained goal and tool retention
                    / requested task scenes
```

Acquisition failure, transport failure, drop, object loss, timeout, and selection-induced disturbance count as failures. Report manipulation-conditional success separately with its exact denominator. Assert numerator/denominator consistency in reporting code; do not repeat the earlier mismatch where an end-to-end numerator exceeded valid successes while invalid trials were described as failures.

Use the current declared 30-degree / 3-cm criteria and settling requirement unless code inspection establishes a different active protocol. Record strict-tolerance outcomes as secondary where available. Any criterion change needs a separate benchmark label.

Report:

- Success counts, denominators, paired effect sizes, and uncertainty intervals.
- Reposition, yaw reorientation, support-face reorientation, and joint pose strata; distinguish yaw/face joint goals where useful.
- Macro-averages across objects/categories as well as task-weighted averages.
- Acquisition/transport success, tool drops, slip, no-contact, timeout, object loss, workspace violations, and safety stops.
- Selection time, model rollout count, evaluated configurations, execution time, and setup assumptions.
- Ranking accuracy on configurations with distinguishable outcomes and regret relative to the explicitly defined diagnostic oracle.
- Selected tool/grasp/fixture frequencies and dependence on object geometry and goal.
- Environmental contact evidence: fixture–object contact, sliding suppression, pivot formation, and completed support transitions when those quantities are actually measured.

Use paired comparisons on common scenes. Account for repeated seeds and multiple tasks from each object with an appropriate clustered or hierarchical analysis. State the resampling unit. Treat category-level conclusions cautiously when the number of categories is small.

Required tables:

1. Configuration catalog, screening funnel, and dataset/split provenance.
2. Eight-arm selection decomposition, overall and by task stratum.
3. Universal fixed vs object/category-specific fixed vs shared task-conditioned selection.
4. Random, geometry, empirical if available, and WM selection against the same resources.
5. Diagnostic selection opportunity, ranking error, and execution ceiling.
6. Failure taxonomy, acquisition/retention outcomes, and compute costs.
7. Genuine transfer results if completed; otherwise an explicit coverage/claim limitation.

## 9. Twelve-hour execution schedule and gates

The schedule is relative to the recorded start time. Use observed throughput to resize jobs. Do not silently extend the deadline, allow unbounded queues, or sacrifice result integrity to fill every cell.

| Elapsed time | Work | Required output / gate |
|---|---|---|
| 0:00–0:45 | Inspect code, resources, active jobs, checkpoints, candidate assets, and data lineage | Start/deadline; authoritative plan; initial handoff; feasible scope |
| 0:45–2:30 | Implement configuration catalog, common scoring, selector interfaces, records, and focused tests | Frozen development manifest; working smoke tests; measured runtime/memory; tested resume |
| 2:30–4:00 | Run small crossed pilot and inspect predictions versus executed outcomes | Selection-opportunity/ranking diagnosis; keep/change decisions based only on development data |
| 4:00–4:30 | Freeze final model, scoring, candidate sets, primary comparisons, test manifests, and job budget | Immutable configs/hashes; expected finish time with safety margin |
| 4:30–8:30 | Main matched comparisons; start rendering completed records in spare guarded capacity | Eight-arm core and specialization comparisons prioritized; quantitative updates |
| 8:30–10:00 | Finish core cells; run only affordable decisive ablations or valid transfer tests | Close quantitative runs; classify incomplete cells honestly |
| 10:00–12:00 | Recompute tables, audit accounting, produce figures/videos/local page, QA, and final handoff | Self-contained report, reproducible records, checked artifacts, resume instructions |

At hour 2.5, estimate total cost using actual throughput and peak memory. Reserve capacity and time for failures and artifact rendering. Declare final sample sizes before test results are inspected. Do not stop or extend test sampling because a significance threshold was crossed.

At hour 4.5, freeze the confirmatory method. Later changes may use development data, but require a new untouched test set or explicitly exploratory labeling. Do not tune on partially completed test outcomes.

At hour 8.5, choose remaining runs by information value and completion likelihood. Finish paired core comparisons before optional variants. If needed, reduce optional breadth and qualitative duration, not the validity of the primary comparison. Predeclare balanced batches so interruption leaves interpretable matched subsets.

At hour 10, reserve the remaining time for analysis and delivery. Do not start an experiment that is unlikely to finish and be checked before the deadline. At the deadline, safely checkpoint or stop only this phase's remaining work, preserve valid outputs, and report final/partial/pending status. Leave no uncontrolled phase queue running without an explicit handoff.

Scope priority:

1. Physically valid selector, common score, resumable records, and end-to-end accounting.
2. Crossed diagnostic and eight-arm decomposition on an independent test set.
3. Universal vs object/category-specific vs shared task-conditioned selection.
4. Strong random/geometry baselines and bounded sequence or joint-search ablation.
5. Genuine category transfer, additional checkpoints, and expanded catalogs.

If resources cannot support item 5, finish items 1–4 and explicitly state that unseen-category generalization remains untested. Do not manufacture that claim by renaming seen objects.

## 10. Execution hygiene, persistence, and reports

- Follow the active repository guard configuration. Use measured memory limits and bounded workers; do not copy obsolete parallelism settings from old handoffs.
- Isolate evolving code from active jobs. Version source/config snapshots and identify the exact code used by every result.
- Persist complete records atomically to real disk. Resume from validated records, not only queue flags. Test interruption/restart on a small phase-owned worker before relying on long runs.
- Keep a job ledger with command, run ID, commit/config hashes, seed, resources, status, duration, and paths. Record exceptions, incomplete runs, and corrections.
- Maintain at least hourly updates to the same method/report/results/handoff documents, with timestamps, verified counts, failure analysis, and next decisions. Provide progress updates without claiming unmeasured gains.
- Preserve failed and negative variants under explicit labels. Never overwrite historical Phase 3.2/3.3 data or modify their benchmark definitions.
- Keep stored per-candidate predictions separate from realized execution outcomes. Record which fields the deployable selector was allowed to access.

Create and maintain:

```text
docs/cross_effector_wm_3_4/
  CLAUDE_INSTRUCTIONS_34.md     # this handoff; preserve as the assignment
  PLAN_34.md                    # frozen operational design, budget, primary claims
  METHOD_34.md                  # actual implemented pipeline and current parameters
  RESULTS_34.md                 # tables generated from validated records
  REPORT_34.md                  # question, method, findings, failures, limits, next steps
  RUN_LOG_34.md                 # timestamped decisions and changes
  HANDOFF_34.md                 # current status and exact resume commands
  CONTROLLERS_34.json           # versioned method/selector configurations
  CATALOG_34.json               # tool/grasp/fixture candidates and provenance
  SPLIT_34.json                 # training/development/test lineage
  MANIFEST_34.json              # task scenes, seeds, eligibility, candidate availability

results/phase_3_4/
  pilot/
  eval/
  logs/
  figures/
  videos/
  artifact/

interesting_results/304/        # copies of final videos/panels plus README
```

Adapt existing infrastructure rather than creating competing sources of truth. If a listed filename already exists, inspect and preserve its contents; do not silently replace prior work. File names may be adjusted to the active conventions if links and handoff remain unambiguous.

## 11. Figures, videos, and final delivery

Follow the current `CLAUDE.md` artifact rules. Build a local report page from verified records; publishing externally is only within an already authorized workflow. Preserve copies of phase videos under `interesting_results/304/` without moving the source assets.

Prioritize scientifically informative visuals:

- A method diagram showing configuration selection outside the common manipulation controller.
- A task–configuration outcome matrix with the WM choice and diagnostic best choice marked separately.
- The eight-arm decomposition and per-task results with uncertainty intervals.
- Matched clips where changing only tool, grasp, or fixture changes the outcome.
- Counterexamples: predicted-best configuration fails, simpler configuration succeeds, or every configuration fails.
- A support-contact example only when the logs actually show its role in success.

Use recorded, counted episodes and accurate split labels. Produce the required clean/contact-annotated views, goal/current sidebars, native-resolution videos, 1.0× playback, synchronized terminal holds and white separators, and readable simulated tool–object/fixture–object force channels. Include the standard overview/mosaic when sufficient records exist. No blank panels or duplicated episodes to manufacture duration. Adapt labels honestly if there are no genuinely unseen categories. Shorten optional video duration when required by the 12-hour budget and report the shortfall.

The final answer must provide:

1. The actual implemented selector and what changed from Phase 3.3.
2. Main results as counts, denominators, paired differences, and intervals.
3. Which of tool, grasp, fixture, and joint selection helped, hurt, or remained inconclusive.
4. Whether specialization outperformed a universal configuration and whether the shared selector transferred.
5. Whether limitations arose from configuration availability, ranking, acquisition/retention, or execution.
6. Paths to authoritative reports, raw records, figures, videos, local page, and resume instructions.
7. Elapsed time, completed/pending work, and a clear statement that proposed or incomplete experiments are not results.

Write in concise professional robotics prose. Distinguish implementation, observation, interpretation, and hypothesis. End with the next experiment justified by the evidence, even if selection provides no gain.
