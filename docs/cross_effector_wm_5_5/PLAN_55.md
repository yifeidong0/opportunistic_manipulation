# Phase 5.5 overnight execution plan

## 0. Purpose and execution contract

Status: PLANNED; this document does not report Phase 5.5 experiments. Written on 2026-11-25 after the completed Phase 5.4 report (23:14 CET). Default allocation: 10 hours from execution start, with at most 2 additional hours for a running confirmation or one decisive repair. Record the actual start and expected completion after profiling. The current request is to prepare this plan; a subsequent execution session should follow it autonomously.

**Objective.** Use a simulator-based teacher to improve two independent state-based learners: (A) a goal-conditioned Diffusion Policy, and (B) a learned dynamics model used by MPC. Collect complete successful trajectories, successful recovery continuations, and unsuccessful alternative actions from the same decision states. Determine which route converts this supervision into sustained task success.

The immediate setting is one screwdriver, one rigid grasp, one wooden box, one fixed rail, and fixed physics. No point-cloud encoder, geometry network, category expansion, grasp selection, or RL fine-tuning is on the overnight critical path. Compact physical/contact descriptors derived from the current state are allowed and explicitly specified below. This is a controlled simulator study, not a perception or generalization claim.

Read `AGENTS.md`, `CLAUDE.md`, `skills/embodied-ai-paper-writer/SKILL.md`, and the relevant method/results playbooks. Follow their evidence and writing standards using the terminology already established here. Preserve existing results and unrelated work. All new implementation, data, checkpoints, and videos belong under:

```text
docs/cross_effector_wm_5_5/     plan, method, results, decisions, resume instructions
scripts/v55/                  new entry points and bounded execution queue
src/opportunistic_play/phase55/ policy, dynamics, data adapters, controller extensions
results/phase_5_5/             registry, datasets, models, evaluations, analysis, videos
interesting_results/55/       curated artifact copies and provenance
```

Use this file as the authoritative execution specification. The accompanying [historical lessons](LESSONS_PHASES_2_TO_5.md) explain the evidence behind the choices. Do not rewrite old phases to make the new method appear stronger.

## 1. Starting evidence and research questions

The final Phase 5.4 confirmation used 96 roots and three tasks, giving 288 paired trials per method. The relevant reference is its **full pool**, not the earlier 72-trial development screen.

| Measured reference, full pool | Reorientation | Reposition | Repose | Total | Physical losses |
|---|---:|---:|---:|---:|---:|
| Simulator selector | 80/96 | 93/96 | 35/96 | 208/288 (72.2%) | 4/288 |
| Full54 | 45/96 | 55/96 | 8/96 | 108/288 (37.5%) | 41/288 |
| Base54 | 34/96 | 46/96 | 7/96 | 87/288 (30.2%) | 37/288 |

Source: [RESULTS_54, sections N–R](../cross_effector_wm_5_4/RESULTS_54.md). Full54 is **F_hybrid_term_A1**: a five-member MLP ensemble, executor/nominal-command conditioning, a settled-end head, and balanced play plus two rounds of on-policy branches. It uses direct regression, **not the mixture decoder**. The mixture was a separate control.

Three findings determine tonight's priorities:

1. Candidate design matters: expanding the pool improved all selectors. Two-step privileged search subsequently reached 27/36 versus 22/36 for one-step search on the same development roots; the sample is too small for a firm gain claim (p = 0.18).
2. Precision matters: the fixed-pool confirmation waterfall assigned 62–76 of 288 trials to reaching the goal support face but missing the pose tolerance, depending on the learned model. This exact count is a **fixed-pool** analysis; recompute it for the new full-pool controllers. Ordinary push/yaw prediction errors around 16 degrees and 4.7 cm are already comparable to or larger than the 15-degree/3-cm task tolerances.
3. More branches alone are insufficient: Phase 5.4 already saved all-candidate counterfactuals and performed two DAgger-style dynamics aggregation rounds. Direct regression barely benefited. A mixture decoder improved flip recall and physical-loss prediction, without closing the control gap.

We therefore test three questions:

- **Teacher coverage:** do targeted refinement, recovery, second-tip routes, and short search raise the teacher's success under the same task definitions?
- **Route A, policy:** can a state-based goal-conditioned Diffusion Policy reproduce successful and recovery behavior, then recover from states visited by its own execution?
- **Route B, dynamics:** do teacher-supported data, executor-consistent macro prediction, multimodal outcomes, and precision supervision reduce candidate regret and improve MPC beyond Full54?

Near-100% teacher success and near-teacher student success are aspirations. They are not assumed prerequisites, guaranteed outcomes, or reasons to relax success criteria. Start learning from the existing teacher while its improvements are tested.

## 2. Shared pipeline and information boundaries

```text
Frozen scene + train roots/goals + existing simulator teacher T0
                              |
          replay audit, failure decomposition, teacher improvements T1
                              |
      successful trajectories + recovery continuations + sibling branches
                  /                              \
  A: state + goal -> Diffusion Policy      B: state + primitive -> dynamics
       action-chunk execution                  learned-state scoring + MPC
                  \                              /
             training-only learner rollouts and new decision states
                              |
            simulator teacher queries / counterfactual simulation
                              |
                 aggregate, retrain, paired development tests
                              |
                freeze -> one new sealed confirmation
```

Keep A and B independently evaluable. A uses no learned world model or simulator future at inference. B scores predicted physical outcomes; it does not use the teacher's future or a hidden policy fallback at inference. Both receive the same current measured state, task goal, and common safety limits. Each controller may use its own causal history.

Privileged means access to simulator **future rollouts for action selection or training labels**. Every learned arm is also state-based in this phase; this does not make it perception-based or deployable on real sensors. A current contact measurement is an observation; a future realized contact is a target, never an inference input.

Use two named teacher variants:

- **T0:** the frozen Phase 5.4 full-pool one-step simulator selector.
- **T1:** the best verified Phase 5.5 teacher. Record its pool, executor, search depth, scoring, and action/time caps. Retain T0 measurements even if T1 improves.

The teacher is a search-limited reference, not a global optimality bound. A policy with continuous actions can occasionally outperform a finite-pool teacher; imitation does not mathematically impose the teacher's measured success as a hard ceiling.

## 3. Gate 0: protect the measurement contract

Complete these checks before substantial collection or training. Timebox to approximately 45 minutes; fix a verified blocking bug before scaling.

### 3.1 Fixed physical system

Reuse the registered Phase 5.4 scene: YCB `036_wood_block` (approximately 93 x 94 x 210 mm, 1.018 kg), `043_phillips_screwdriver:g0`, rigid attachment, finite table edge at y = -0.22 m, and the 10 x 10 x 300 mm rail at center (0.09, 0.02, 0.005) m, yaw 90 degrees. Preserve the registered collision geometry and friction. Load and hash the actual registry; these numbers are orientation information, not a replacement for it.

Primary starts retain the registered broad-side start distribution and its small pose jitter. Intermediate faces arise through execution. Other start faces and synthetic pre-pivot resets are a separately labeled training/stress stratum; do not replace difficult evaluation starts with them. Every constructed training root must pass physical validity checks, and its origin must remain recorded.

### 3.2 Reproduction and action replay

- Reproduce a small balanced subset of T0 and Full54 from recorded snapshots with the original protocol and checkpoints. Use old trials only as reproduction/development evidence.
- Preserve `restore_canonical_v1` for primitive-based comparisons. A hypothetical branch must start with exactly the controller state/reset convention used when its action is actually executed.
- Audit the native 7-D `tr['action']` interface in `phase311/exec311.py` and its robot controller. Record units, scaling, coordinate frame, clipping, gripper channel, control rate, and whether each field is a target or increment. Do not assume it is joint position or Cartesian velocity from its dimension.
- Replay 12 complete teacher action sequences, covering planar motion, flip, recovery, and refinement. Log controller resets, reflex application, and primitive boundaries. A logged post-reflex command must not receive an unintended second transformation.
- Repeat 12 critical root/action pairs three times to estimate simulator replay variance. Count these repetitions as validation cost, not new coverage. Compare canonical replay and uninterrupted execution separately.
- If replay error exceeds the required precision, first audit state restoration, controller targets, action alignment, and solver initialization. Report remaining contact sensitivity; do not train a deterministic point predictor against an unexplained inconsistent target.

### 3.3 Data and metric integrity

- Separate `tool_contact_lost`, `physical_object_loss`, `safety_abort`, `entry_failure`, and `timeout`. An infeasible entry is not a physically dropped object.
- Preserve terminal and intermediate physical-loss events according to the registered rule. A dangerous branch that happens to return to the table must not silently become a safe example.
- Store action/state alignment explicitly: T actions accompany T+1 states. A macro endpoint includes release and settling; a 40-tick endpoint is a different target.
- Prove that future states, future contacts, and teacher scores can be replaced with noise without changing a learner's inference inputs.
- Audit minibatch IDs against the requested subset; Phase 5.4 had a sampler that ignored data-size restrictions. Save unique root/group counts and actual sampled-ID statistics.
- Audit ranking validation. The inherited trainer includes a rotation-magnitude ranking diagnostic. The primary score here must rank **actual goal costs on the same roots**, not prefer larger rotations regardless of goal.
- Check that every full-pool candidate has a valid input contract for every compared WM. Report family-specific admission rates. Zero-filled nominal commands must carry an explicit missing-contract mask; they must not silently remove edge flips from one arm.

Output: `registry/contracts55.json`, `analysis/replay_audit55.json`, and a short Gate 0 verdict.

## 4. Evaluation panels and fair comparisons

Freeze new manifests before examining new results. Use a Phase 5.5 namespace/salt and verify snapshot hashes and root ancestry against earlier data. Numeric root IDs alone do not establish independence.

| Panel | Purpose | Default size |
|---|---|---:|
| Replay/fit audit | Implementation and learnability checks | 12 replay roots; 32–64 training examples |
| Smoke55 | Fast closed-loop diagnosis | 8 roots x 3 tasks = 24 trials |
| Dev55 | Model selection and repair | 24 roots x 3 tasks = 72 trials |
| ValPred55 | Frozen offline root groups and calibration | 64 decision roots, complete candidate groups |
| RecoveryDev55 | Recovery-specific diagnosis | 24 disturbed, still-recoverable states |
| Test55 | New sealed final comparison | 96 roots x 3 tasks = 288 trials/method |

Derive train, validation, development, and test partitions at the **ancestor root/trajectory** level. All siblings, windows, augmentations, recovery branches, and goal relabelings of an ancestor stay in its partition. ValPred55 may be used for checkpoint selection; it is validation, not final test. Dev55 learner states must never enter training. Generate separate training roots for aggregation.

Tasks and primary success rules remain those of Phase 5.4: reorientation, reposition, and repose; 15 degrees and 3 cm where scored; reposition's existing loose orientation bound; 30 hold ticks and no physical loss. Preserve exact goal generators and task masks. Report yaw-only and face-change strata separately. A second-tip/180-degree challenge may be added as a distinct stress panel, never mixed into the historical primary task denominator.

Use the original episode cap for historical reproduction. If T1 or a new learner needs an adaptive cap, register one common extended-cap protocol and rerun T0 and Full54 under it. Show both results. Count navigation, recovery, release, and settling time; changing a candidate never resets the episode budget. Report wall-clock inference latency separately from simulated task time.

For Route B attribution, compare models using the same candidate generator, feasibility checks, executor, cost, and horizon. Maintain both the old full pool P54 and a new frozen pool P55 if teacher changes require one. Measure T0/Full54 under P54; measure the old model and new model under P55 wherever compatible. If a new primitive cannot be represented by the old model, report a common supported-pool comparison plus an expanded-system comparison, with the incompatibility explicit.

If T1 searches two primitives, retain a `T1-one-step` version with the same pool/executor. Compare one-step WM-MPC against that matched reference to isolate prediction error, and against full T1 to measure the remaining total system gap. A mismatch in search depth must not be counted entirely as world-model error.

Route A is a different action-selection mechanism. Compare complete-task success under the same environment, goals, feedback availability, safety rules, and simulated-time budget; do not describe it as a fixed-candidate ranking ablation.

## 5. Teacher improvement: make successful sequences and recoveries available

Work from measured teacher failures, prioritizing the largest source. Begin T0 demonstration collection immediately after Gate 0; use a versioned T1 only after its local checks pass. Teacher improvement must not consume the entire night.

### 5.1 Precision and finish behavior first

The inherited full pool includes goal-directed yaw and slides; preserve them. Add small, bounded variants spanning approximately 2–10 mm translation and 2–10 degrees yaw, with calibrated duration/contact depth. Audit whether these commanded scales actually produce small effects. The simulator teacher evaluates their physical outcomes.

For repose, use a registered sequence of orientation correction, settling, yaw correction, planar correction, and final verification. Recheck orientation after translation; reopen orientation correction if it drifts outside the frozen hysteresis band. Do not repeatedly execute a large primitive once a small correction is needed. Navigation failures return to replanning within a bounded budget.

A refinement module is shared by compared MPC arms and included in teacher demonstrations. If a deterministic servo is separately added, label and ablate it; do not attribute its gain to learned dynamics.

### 5.2 Complete face-change routes

Retain table, rail, and table-edge routes. A route includes preparation, contact establishment, rotation, release, and stable landing. For second-tip, measure the support face and tool approach again after the first landing; instantiate the second contact in that new state. Do not append an unchanged first-tip action or assume an object has already settled.

For edge flips, explicitly test transport, overhang, insertion/lift reachability, maintained contact, and return to supported landing. Keep the physical-loss rule fixed and log maximum overhang, contact impulses, and minimum support margin. Do not remove all edge actions with a blanket edge penalty, or lower the loss penalty to force them.

### 5.3 Recovery trajectories

Collect recoveries from failures that leave the object on the table: lost tool contact, stalled/slipping pivot, wrong landing face, excess yaw/translation, and a failed first tip. Prefer naturally encountered states. Add bounded training-only perturbations to successful trajectories when natural failures are scarce, recording where the perturbation occurred.

From each failure state, ask the teacher for a new continuation. Keep the actual robot/object state and causal history. An object already physically lost is an absorbing task failure, not a recovery episode that can be reset back onto the table and labeled successful.

A **recovery demonstration** starts at the disturbed state and contains corrective teacher actions that succeed. Retain the bad prefix for dynamics learning and failure analysis; exclude the deliberately wrong prefix from positive behavior-cloning supervision. Also record naturally successful complete trajectories that include a recoverable mistake, with segment quality annotations.

### 5.4 Bounded longer search

Test one-step versus depth-2 simulator search on identical development roots before adding depth. Use a small beam (initially 3–4) with first-step diversity across feasible route families. Reserve a preparation candidate even if it does not immediately reduce pose error. Otherwise a beam of only the lowest immediate costs can eliminate the route it is meant to discover.

Recompute geometry, contacts, candidate actions, and feasibility from each simulated successor. Preserve incoming action/controller state consistently. Depth 3 is permitted only for a diagnosed second-tip/preparation failure after depth 2 demonstrably helps. Store every simulated transition and charged tick, including discarded branches.

Set a two-hour initial teacher-repair limit. A teacher reaching 90–95% on Dev55 is an engineering target, not an established outcome. At the limit, freeze the best reproducible T1, document unresolved failures, and continue both learner routes. Include all task attempts in teacher success denominators.

## 6. Shared data collection and sampling

### 6.1 Three connected stores

| Store | Contents | Training use |
|---|---|---|
| `D_demo` | Complete goal-conditioned successes, causal observations, native actions, goal masks, segment annotations | Diffusion Policy and BC control |
| `D_recovery` | Disturbed-state snapshots, successful corrective continuations, failed recovery attempts with separate flags | Positive suffixes for policy; all transitions for WM |
| `D_cf` | Same-root candidate groups, complete simulated futures, success/failure/loss, duration, settled endpoints | Dynamics, calibration, same-root ranking |

Teacher-selected and unselected branches are both physical data. Only verified good action continuations are policy demonstration targets. Goal-directed collection should be called teacher-guided interaction, rather than presented as entirely goal-free play.

Use the graph/archive for root selection, deduplication, and verified transition tracking. A reset is not a manipulation edge. Coarse cell adjacency does not prove that two continuous states or action chains compose; require replay for a claimed route.

### 6.2 Initial budget, then evidence-based expansion

Defaults, to refine once from a 15-minute throughput pilot:

- First learning batch: 60–100 successful trajectories across all three tasks, including at least 15 successful recovery continuations if obtainable. Start training then; do not wait for the entire collection.
- Main batch: target 240–480 successful trajectories, including 60–120 recovery continuations, spread over at least 120 independent training start/goal draws. Count unique starts separately from new goals at a reused start.
- Counterfactual store: initially 250–500 distinct decision roots with the complete feasible P55 pool at each, typically 12–24 candidates. Add 4–8 local perturbations only at informative boundaries; allow at most 32 candidates per targeted root unless profiling justifies more.
- Preserve at least 20% exploratory/coverage roots in WM collection. The remainder mixes teacher-visited, learner-visited, preparation/second-tip, and near-goal states. Cap any one trajectory's contribution so long navigation does not dominate minibatches.
- Aggregate one learner round per route by default, a second only if the first improves held-out regret or control. Every simulator call, including teacher search, alternative branches, restore validation, and recovery probing, counts toward acquisition cost.

These are collection targets, not a claim that these counts guarantee learning. If a route has no successful examples, report its count and improve the teacher route before oversampling failures or claiming coverage.

### 6.3 Balanced batches with useful diversity

Use two sampling axes rather than overlapping percentages:

1. Attempt family: target 50% face-change routes (table/rail/edge/second-tip) and 50% planar/yaw/refinement. Adapt within each half to missing support transitions and measured error. Report attempted and **realized** face changes separately.
2. Outcome/source: maintain successful/failed matched siblings, learner-state examples, and a substantial near-goal refinement quota (initially 25–30% of all examples). Physical losses are a separate overlay with their prevalence reported, not a fake mutually exclusive primitive family.

Do not force these training proportions onto validation. Evaluate natural-frequency data and a separately balanced critical-mode challenge. If loss examples are oversampled, calibrate the resulting probabilities on a representative calibration split.

Avoid spending new simulation on an identical state/action/executor tuple; reuse its label. Small parameter changes are useful only when testing sensitivity or crossing a mode boundary. Track exact duplicates and near duplicates separately. Permit a budgeted, labeled replay subset to measure contact stochasticity; these repeats earn no coverage credit.

### 6.4 Record schema

For each root/group/trajectory, save:

```text
ancestor_id, root_id, snapshot_hash, split, source, acquisition_round
scene/physics/executor/controller hashes, teacher_version, RNG streams
current object pose + velocities; robot joints/velocities; TCP pose
current contacts + causal history; fixed grasp/fixture constants
goal pose, task mask, remaining budget                 # policy / scoring only
candidate primitive + parameters + maximum duration
nominal action contract + validity mask                # known before execution
native executed actions + feedback states              # labels / replay
time-resolved contacts and factorized mode annotations
fixed-time endpoints; release endpoint; settled endpoint; actual duration
support face; any physical loss; contact loss; entry/safety/timeout flags
teacher-selected / unselected / recovery / intervention markers
goal costs computed from physical targets; optional searched continuation cost
```

Keep immediate physical cost and depth-2/3 cost-to-go distinct. A macro WM trained on one primitive should match that primitive's physics; it cannot learn a two-step value simply by relabeling its terminal pose loss.

## 7. Route A: goal-conditioned Diffusion Policy

### 7.1 Model and action interface

Train a compact state-conditioned action-diffusion policy with a small temporal denoiser. Prefer the official Diffusion Policy low-dimensional implementation or a minimal isolated adapter. A conditional 1-D U-Net is the default; a Transformer is not a requirement for this policy experiment. Reuse an existing denoiser only after verifying its action normalization and conditioning. Record parameter count, training time, and inference latency.

The policy models an action chunk:

\[
 A_t \sim \pi_\theta(A_t\mid o_{t-L:t},g,b_t),\qquad
 A_t=(a_t,\ldots,a_{t+H_a-1}),
\]

where observations contain current object pose/velocity, robot joint state, TCP state, current contact summaries and history; g contains relative goal pose and task masks; b_t is remaining budget. Tool/grasp/fixture identity is constant and needs no embedding. Fixed environment-relative distances are permitted. Exclude future modes, teacher actions, teacher rankings, benchmark IDs, and hidden target-selection information.

Default observation history: 4 control steps. Predict 16 control commands and execute 2 before observing/replanning; test one alternative execution length (1 or 4) if the smoke test indicates delayed correction or excessive replanning. A 16-step chunk need not contain the whole flip; overlapping closed-loop chunks must preserve contact and progress. Include a padding mask at episode boundaries and do not cross resets when constructing training windows.

Use the audited native action interface. Lock the gripper command for rigid attachment rather than learning an irrelevant degree of freedom. All observation/action normalization is fit on training data only. Use a continuous rotation representation with tested conversion back to SO(3).

Audit controller discontinuities at teacher primitive boundaries. If logged native commands require an unobserved controller reset to replay, resolve that contract before policy training: for example, export equivalent absolute controller targets and verify their uninterrupted replay, or collect continuous teacher demonstrations through a consistent low-level interface. Re-run the relevant teacher reference after such a change. Do not give the student future teacher boundary labels as hidden assistance.

Policy inference draws one action chunk; it does not simulate alternatives or select the best of several samples using future truth. Common instantaneous safety clipping/reflexes are allowed and intervention rates must be reported. A primitive-level policy may be implemented as a diagnostic fallback if low-level imitation fails, but label it separately; it is not interchangeable with direct action diffusion.

### 7.2 Fast validation before scaling

1. **Action replay:** recorded teacher commands reproduce the teacher trajectory under the declared interface.
2. **Tiny fit:** overfit 8–16 successful trajectories. Check action error and replay success from their training starts. Failure here is an interface/optimization problem, not a need for more demonstrations.
3. **Held-out smoke:** compare Diffusion Policy against a small goal-conditioned BC/GMM control trained on the identical trajectory set. Both execute the same action interface and use the same history.
4. **Goal use:** change/shuffle the goal on fixed observations and inspect actions; evaluate a no-goal or goal-shuffled control on the smoke panel. Guard against learning a fixed flipping routine.
5. **Recovery:** measure success from held-out disturbed states, separately from ordinary starts. Compare success-only demonstrations versus demonstrations plus recovery suffixes at matched training-window count, with trajectory diversity reported.

Train with EMA and bounded checkpoints; select on held-out rollout performance as well as action loss. Start with short training blocks (approximately 15–30 minutes), not an unconditional long run. If training and validation losses plateau without control improvement, inspect concrete failures before increasing capacity.

### 7.3 Policy DAgger

Roll out the student on training roots; query T1 at states it actually visits. Run a teacher continuation from that saved state to obtain corrective action chunks. Execute the teacher actions only in the labeling branch, unless an explicitly labeled assisted-training rollout is being collected. The autonomous student's success counter does not receive teacher rescue credit.

Prioritize recoverable drift, contact loss, failed first tips, and inaccurate post-tip alignment. Keep some uniform queries so uncertainty cannot hide systematic errors. Failed teacher queries remain WM data and teacher failure records, not positive imitation targets. Aggregate old/new trajectories with explicit source weights; do not let a few long recovery rollouts erase ordinary goal reaching.

## 8. Route B: bootstrap physical dynamics and MPC

### 8.1 First isolate data from architecture

Run a fresh Full54-recipe model on the new teacher/counterfactual data before changing all components. Compare it with the same recipe on size-matched Phase 5.4-compatible data. Use the same training steps and holdout groups, and include one warm-start versus from-scratch check only if it answers a concrete optimization concern.

Then combine the previously separate pieces: primitive/executor conditioning, a settled-end target, and a multimodal decoder. This combination was not the frozen Full54. More all-candidate data or a new DAgger round by itself must not be claimed as a new mechanism.

### 8.2 Prediction target and causal conditioning

Retain a tick model for short-horizon diagnostics and predict whole-primitive physical outcomes for ranking:

\[
 p_\theta(s_{t+\tau},\tau,z_{t:t+\tau}\mid s_t,h_t,u,\eta),
\]

where u specifies the candidate primitive and intended maximum duration, h_t is causal history, and eta specifies its fixed executor configuration. Actual stopping time tau is a target. A physical dynamics predictor does not take the task goal as an input. Goal dependence enters action construction and MPC scoring.

For a tick model, a command actually known at that tick is a valid action input. For a macro closed-loop primitive, future feedback-adjusted commands are unknown at decision time. Train the macro model from the known primitive/controller specification, not a privileged realized action sequence that will be unavailable during planning. If nominal commands are included, use the same nominal generator in collection and inference and include a missing-contract mask. Evaluate realized-command conditioning only as a labeled diagnostic.

Predict terminal position, rotation, linear/angular velocity, duration, support face, and physical loss; include trajectory checkpoints for transient risk and contact changes. Keep fixed 40-tick prediction and settled-end prediction separate. Edge flips lasting well beyond 40 ticks need full macro targets; cropping them to a short window cannot supervise landing accuracy.

### 8.3 Multimodal and contact representation

Use a compact ensemble with a conditional mixture decoder as the first improved WM. Separate:

- Contact relations: tool/object, object/table, object/rail, potentially simultaneous.
- Kinematic contact behavior: stick, slide, pivot, separation, with an unknown/ambiguous label where necessary.
- Events: support-face change, release, physical loss.

These are not one mutually exclusive list. Predict their probabilities and use a soft mixture over physical outcomes. Avoid a hard predicted-mode gate that makes one classifier error determine the entire future. Do not average rotations across incompatible landing modes before computing goal cost.

Train conditional continuous residuals for each outcome, with a separate small-motion refinement branch or scale-aware residual loss. Evaluate soft routing against the single-head model using matched parameters/data where feasible. Include an **oracle-mode diagnostic**: if true future mode does not improve state prediction, prioritize the decoder/state/action representation rather than more mode-classifier engineering. Phase 4.1 already observed this failure pattern.

Keep optional local features compact: proposed contact point/normal, lever arm, support direction, rail gap, edge margin/overhang, approach direction, and intended duration/speed. Compute them before execution from the fixed scene/current state. Do not add PointNet or high-dimensional patches tonight. Geometry descriptors have previously been null ablations; test this addition only after the simpler input is learnable.

### 8.4 Precision and training objective

Small motions deserve explicit coverage and normalized error. The near-goal store should contain short pushes/yaw arcs, their no-motion/slip alternatives, and corrective outcomes from the same root. Weight by independent root/stratum, not by how many correlated ticks a trajectory produces.

A practical objective is:

\[
 \mathcal L = \mathcal L_{\mathrm{pose/velocity}}
 +\lambda_z\mathcal L_{\mathrm{mode/support}}
 +\lambda_\ell\mathcal L_{\mathrm{physical\ loss}}
 +\lambda_\tau\mathcal L_{\mathrm{duration}}
 +\lambda_r\mathcal L_{\mathrm{same\ root\ ranking}}.
\]

Use geodesic or validated manifold-consistent rotation error and clearly normalized position units. Inspect per-head gradient magnitudes; a large variance estimate must not suppress action dependence, as happened in Phase 3.7. Validate action shuffling and parameter perturbation sensitivity on training and held-out data.

On a small development diagnostic, substitute simulator terminal pose only, or physical-loss labels only, into the otherwise unchanged candidate scorer. These explicitly privileged substitutions estimate which prediction error most changes decisions; they are not deployable methods. Use this evidence to allocate effort between precision, modes, and risk rather than adding all heads indiscriminately.

Ranking supervision compares simulator and predicted costs for sibling candidates under multiple training goals:

\[
 \widehat J_i(g)=\mathbb E_{s'\sim p_\theta(\cdot\mid s,u_i)}[C_g(s')],
 \qquad
 \mathcal L_{\mathrm{rank}}=
 \sum_{(i,j):J_i+\delta<J_j}\log\!\left(1+\exp((\widehat J_i-\widehat J_j)/T_r)\right).
\]

The margin delta suppresses near-ties and replay-noise ambiguity. T_r sets the loss scale. Include a comparison without ranking loss. A goal-independent forward interface does not make training immune to goal bias: retain physical-state supervision, use diverse train goals/task masks, and validate on disjoint goals. Keep teacher cost-to-go supervision out of this one-step physical ranking term.

### 8.5 MPC scoring and uncertainty

Score each physical outcome sample with the goal cost and average the costs, with calibrated physical-loss risk and the common time/preparation costs. Do not use the most favorable predicted sample. Report both mean-cost and one calibrated risk variant if risk calibration is adequate; a larger uncertainty penalty can create no-motion paralysis.

For the initial comparison, retain one-primitive MPC so model quality can be isolated. Add depth-2 learned macro search only after one-step predictions and candidate regret improve, using the same search structure as its simulator reference. Generate successor proposals from predicted robot/object/contact states, or explicitly account for missing terminal robot state with a tested canonical re-approach. Never use a ground-truth simulated successor to silently initialize learned depth-2 planning.

Diagnostic uncertainty statistics must distinguish disagreement between ensemble members from conditional outcome variation. If uncertainty is uninformative, retain it as a diagnostic rather than a trusted safety guarantee.

### 8.6 Dynamics aggregation

Roll out the learned MPC on training roots. At selected new decision states, simulate the complete candidate group and save every outcome. Query roots where the learned and teacher selections disagree, a predicted flip does not occur, an apparently safe action causes loss, or refinement repeatedly overshoots; retain a uniform query fraction.

This is DAgger-style **dynamics dataset aggregation**, distinct from policy DAgger's expert-action targets. Share state/root archives between Routes A and B, but preserve label roles and source tags. After each round, measure fresh root-group regret and precision, not just training loss. Stop adding the same type of data after two no-gain rounds; run the diagnostic decision tree in Section 11.

## 9. Minimal ablation matrix

Screen on Smoke55, evaluate informative candidates on Dev55, and confirm only a frozen shortlist. Single-seed screens are exploratory; repeat the chosen models with three training seeds before making a robust gain claim where the budget permits.

| ID | Change / comparison | Question |
|---|---|---|
| T0 vs T1 | Old teacher vs refined teacher under matched caps | Can search/execution solve more tasks? |
| T1 depth 1 vs 2 | Same pool/executor | Does non-greedy preparation matter? |
| A-BC vs A-DP | Same goal-conditioned demonstrations and action interface | Does action diffusion help imitation? |
| A-DP-S vs A-DP-SR | Successes only vs plus recovery, matched window count | Does recovery supervision improve robustness? |
| A-DP-SR vs A-DP-DA | Add one policy DAgger round | Does learner-state supervision transfer? |
| B-olddata vs B-newdata | Full54 recipe, matched count/steps | Does teacher-supported collection help on its own? |
| B-demo vs B-CF | Selected trajectories vs matched candidate groups | Do alternative physical outcomes help ranking? |
| B-CF vs B-mode | Add multimodal settled-end prediction | Does the decoder resolve flip/loss ambiguity? |
| B-mode vs B-prec | Add refinement data / residual supervision | Does final pose accuracy improve? |
| B-prec vs B-rank | Add true-goal same-root ranking loss | Does better scoring improve chosen actions? |
| B-rank vs B-DA | Add learner-state dynamics aggregation | Is the remaining gap distribution shift? |
| B-final depth 1 vs 2 | Only after prediction gates | Does learned longer search retain teacher benefits? |

Run the central A and B comparisons before optional architecture experiments. The seven ideas from the discussion are covered by matched counterfactuals, balanced modes, multimodal prediction, local physical descriptors, ranking supervision, aggregation, and separate evaluation. Their usefulness is tested rather than assumed. A compact x0-DiT **world model** on the same data is a stretch ablation only; it must not displace the requested Diffusion Policy route or the ensemble WM route.

Minimum overnight deliverable: T0/T1, Full54, A-DP-SR, A-DP-DA, B-newdata, and one combined B-mode/precision/ranking model with its data-only control. Run the remaining single-component ablations as short screens or targeted diagnostics, with priority to recovery supervision, precision, and aggregation. Freeze this priority before looking at the new results; unfinished cells stay explicitly pending. The matrix is not an instruction to train a dozen large models before either route receives its first closed-loop test.

Data-size points, if time remains: nested 25%, 50%, and 100% subsets by ancestor root, with actual sampler assertions and matched training/checkpoint selection. Report independent roots, candidate groups, native actions, and charged ticks; a million correlated windows is not a million independent interactions.

## 10. Metrics and decision criteria

### 10.1 Teacher and controller metrics

Report k/n sustained successes for each task and aggregate; goal-face attainment; realized stable face changes; lying-to-lying changes; final position/orientation mean, median, and upper tail; physical losses; contact losses; safety aborts; timeouts; recovery successes/attempts; decisions, simulation ticks, and inference latency. Separate successful-trial errors from all-trial errors. Account for every attempted trial and any predeclared invalid-scene rule.

For MPC, compute regret from the **same current root and same candidate set**:

\[
 r(s,g)=J_{\mathrm{sim}}(s,u_{\mathrm{chosen}},g)
        -\min_{u\in\mathcal U(s)}J_{\mathrm{sim}}(s,u,g).
\]

Use tolerance-aware top-k recall when several actions are equivalent. Report teacher-solvable subsets as supplementary, always alongside all-task success. Estimate paired intervals with root-level clustering across the three tasks; report training-seed variation separately. A selected best seed is not a three-seed result.

### 10.2 Prediction metrics

Report terminal SO(3) and position error for ordinary motion, near-goal refinement, table/rail pivots, edge flips, first-tip, second-tip, and recovery. Include mean/median/p90 and counts. Report fixed-horizon and settled-end errors separately.

Measure support-face accuracy; flip precision and recall together; contact-mode macro-F1; physical-loss precision–recall, Brier score, reliability, and false negatives at a fixed intervention rate. AUROC alone can look good under extreme imbalance. For multimodal predictions include distributional scores and true-outcome likelihood/coverage; best-of-K error is a diagnostic only, since MPC does not know which sample is true.

Evaluate both frozen teacher-state groups and fresh learner-state groups. Include no-motion, frozen Full54, and simulator replay variability. Track error at short, 40-tick, and whole-primitive horizons where available.

### 10.3 Engineering targets, not guarantees

- Teacher: aim for at least 90% on Dev55 without higher physical loss; approach 100% by resolving named remaining failures, not by removing them.
- Near-goal prediction: aim for median error below 5 degrees and 1 cm, with p90 below the task tolerance. Report actual counts and tails even if the target is missed.
- Critical macro prediction: aim for at least 25% lower error than frozen Full54 on matched successful and failed critical candidates, together with at least 30% lower same-root regret. A 10-degree median is a stretch target, not a universal necessary/sufficient threshold for control.
- Stage promotion: require a consistent improvement on the named primary metric without a material loss-rate regression; primary control target is at least +10 percentage points over rerun Full54 on the same protocol. Use small screens for diagnosis, not definitive significance claims.
- Near-teacher target: report the absolute success gap and gap closure `(student - Full54)/(teacher - Full54)` when its denominator is positive. Reaching 80% of teacher SR is an intermediate target; parity means a predeclared 5-percentage-point margin and an interval narrow enough to support it. A nonsignificant difference does not establish parity.

The earlier chat's recall/accuracy thresholds and estimated 80–95% teacher retention were suggestions, not measured laws. Do not claim they imply a specific MPC success rate.

## 11. Diagnostic branches when a gate fails

| Observation | Next bounded test | What not to repeat blindly |
|---|---|---|
| Teacher fails near the goal | Inspect realized small-motion effects, goal masks, hold logic, orientation drift | More flip-biased play |
| Teacher has no working flip route | Validate contact geometry/execution; search a short preparation chain | Larger WM / policy training |
| Recorded actions do not replay | Audit controller state, reflex, units, boundaries | Behavior cloning on inconsistent commands |
| DP cannot fit a few trajectories | Check time alignment, normalization, goals, padding, action parameterization | Collect thousands more demos |
| DP fits training but fails novel starts | Compare recovery coverage, shorter action commitment, policy DAgger | Longer open-loop chunks by default |
| WM cannot fit 32–64 clean deterministic examples | Audit targets, rotation decoding, inputs, loss scaling, duplicate-state inconsistency | More epochs on the entire archive |
| Oracle modes do not improve WM | Inspect continuous decoder and action/controller specification | More mode classes |
| Overall WM error improves but regret does not | Use true-goal sibling ranking and near-tie analysis | Select checkpoint by aggregate MSE alone |
| Frozen-root regret improves but control does not | Inspect learner distribution, precision, risk, terminal consistency | Unconditional longer imagination |
| Risk penalty lowers losses but stalls | Check calibration and action progress; compare identical cost rules | Increasing the penalty until everything holds |
| Both students fail on the same states | Inspect teacher labels/coverage and shared executor first | Independent large architecture sweeps |

At each repair, write the observation, hypothesis, one changed mechanism, expected measurable effect, result, and keep/reject decision. After two failed repairs of the same mechanism, change the diagnosis or return the negative result. Do not spend the night renaming equivalent models.

## 12. Overnight allocation and resource controls

| Elapsed time | Work | Required checkpoint |
|---|---|---|
| 0–0.75 h | Gate 0, manifests, 15-minute throughput pilot | Audited contracts; measured ETA; reproduction |
| 0.75–2.5 h | T0 collection; bounded T1 refinement/recovery/search | First usable demos and CF groups; teacher failure map |
| 2–4 h | DP tiny-fit + first training; WM data-only then multimodal/precision | Both routes have a closed-loop smoke result |
| 4–6 h | One policy DAgger round and one WM aggregation round; focused ablations | Matched development tables and prediction curves |
| 6–7.5 h | Repeat promising configurations; freeze pool/teacher/learners | Frozen shortlist, hashes, confirmed resume state |
| 7.5–10 h | Sealed comparison and evidence rendering | Paired results, failure taxonomy, videos, handoff |
| Optional 10–12 h | Finish started confirmation or one predeclared decisive repair | Honest completed/partial denominators |

CPU collection may overlap one GPU training job if resource measurements permit. This is bounded job scheduling, not authorization to spawn additional agents. Give each route a first training and smoke evaluation before spending all remaining GPU time on one route. If the final 288-trial panels cannot finish, complete a predeclared common prefix (for example 48 roots x 3 tasks), label it partial, and preserve the resume command; never stop selectively after favorable episodes.

At drafting, available hardware was a 31-GiB RAM laptop with an 8-GiB RTX 3080 GPU and approximately 74 GiB free disk; remeasure at launch. Start with at most four simulator workers and one GPU trainer, using the existing `scripts/guard/launch.sh`/queue infrastructure after reading its active limits. Reserve at least 6 GiB available host RAM and approximately 2 GiB VRAM for the desktop. Initial new-data budget: 20 GiB; stop new acquisition before disk falls below 25 GiB. Adjust downward if other user workloads increase.

Chrome and unrelated applications remain running. Do not delete old artifacts or invoke earlier pruning scripts. Keep new data compact: root snapshots once, compressed numeric transitions, selected checkpoints (`best`, `last`, and frozen milestones), and stream-rendered videos. Do not save RGB frames for every counterfactual branch by default.

Use a Phase 5.5-specific thermal pause mechanism based on the measured GPU; the old `thermal41.sh` can relaunch old queues and must not be reused verbatim. Track temperature and throttling; checkpoint and pause phase-owned jobs safely when required.

Every finished trajectory/group is committed atomically to disk with IDs and hashes. Checkpoint model/optimizer/EMA/RNG/dataset-sampler state every few minutes. Resume from durable manifests, not a queue's stale done flag. Test interruption and restart on one small phase-owned job. Laptop closure may suspend execution; promise resumability, not compute while suspended.

## 13. Required outputs and morning report

Keep `METHOD_55.md`, `RESULTS_55.md`, `DECISIONS_55.md`, `RUN_LOG_55.md`, and `HANDOFF_55.md` current during execution. Create a documented resume entry point early, after its implementation; do not advertise a nonexistent script as runnable. The handoff must identify checkpoint paths, frozen configs, completed cells, remaining cells, and one exact resume command.

The morning report must answer:

1. How much did T1 improve over T0, on which tasks, and at what search/interaction cost?
2. Did Diffusion Policy learn the task and recover autonomously? What did recovery data and policy DAgger add?
3. Did the improved WM lower critical-mode **and refinement** error, improve same-root ranking and loss calibration, and close the Full54 control gap?
4. Which route gives the strongest verified result, and what single unresolved bottleneck should be tested next?

Required evidence:

- Training/validation curves for policy and WM, with error units, data versions, optimization steps, wall time, and overfit/underfit diagnosis.
- Dataset coverage/source summaries: roots, goals, support transitions, actions, successful recoveries, losses, repetitions, and acquisition cost.
- Synchronized same-scene comparisons: T0/T1, Full54, Diffusion Policy, and improved WM-MPC. Include representative successes and failures; do not select only scenarios where the new method wins.
- A prediction video showing simulator trajectory and WM samples/probabilities at fixed, intermediate, and settled endpoints. Include small-refinement errors as well as dramatic flips.
- A recovery video with the failed prefix, intervention boundary, corrective actions, and measured final success. Distinguish autonomous student recovery from teacher rescue.
- A compact play/counterfactual demonstration showing the same root and divergent actions/outcomes, plus root/transition diversity plots in original physical coordinates. A 2-D embedding is illustrative, not the sole coverage metric.
- Native-resolution 1.0x task comparison videos, synchronized terminal holds, goal/current sidebars and clean/contact-annotated examples per `CLAUDE.md`; copies and a provenance README under `interesting_results/55`. Do not pad duration with duplicate episodes. Rendering must not delay the core experiments.

Report new results as measured, pending, failed, or not run. A strong negative diagnosis is preferable to a success claim based on a changed denominator, extra simulator access, or a favorable seed.

## 14. Verified implementation and literature references

Read before implementing adapters:

- `scripts/v54/mpc54.py`: current goals, caps, candidate pools, canonical execution, simulator ranking, and record format.
- `scripts/v54/branch54.py`: existing all-candidate dynamics store and acquisition flags.
- `scripts/v54/train54.py` and `src/opportunistic_play/phase54/model54.py`: Full54 inputs/targets, model variants, sampler fixes, validation and inference contracts.
- `src/opportunistic_play/phase311/exec311.py` and `src/opportunistic_play/phase38/exec38.py`: actual executed commands, controller restoration and trajectory logs.
- `scripts/v54/scene54.py`, `physics54.py`, and `results/phase_5_4/registry/`: physical configuration and provenance.
- `scripts/v54/mpcvid54.py`, `wmvid54.py`, and `scripts/guard/launch.sh`: evidence generation and bounded jobs.

Foundational references, checked when writing this plan:

- [Diffusion Policy: Visuomotor Policy Learning via Action Diffusion](https://diffusion-policy.cs.columbia.edu/) (RSS 2023): conditional action diffusion and receding-horizon execution. This plan adapts its low-dimensional policy to explicit pose goals; diffusion policy learning is distinct from diffusion dynamics prediction.
- [A Reduction of Imitation Learning and Structured Prediction to No-Regret Online Learning](https://proceedings.mlr.press/v15/ross11a.html) (AISTATS 2011): expert queries on learner-visited states motivate Route A aggregation. The theorem does not establish guarantees for our approximate simulator teacher or stochastic policy implementation.
- [Deep Reinforcement Learning in a Handful of Trials using Probabilistic Dynamics Models](https://arxiv.org/abs/1805.12114) (NeurIPS 2018): probabilistic ensembles and uncertainty propagation motivate the WM reference. Performance on these contact transitions remains an experimental question.

The overnight priority is a clean causal comparison between teacher-distilled control and teacher-bootstrapped dynamics planning, with enough successful preparation, recovery, and precision behavior to test both seriously.
