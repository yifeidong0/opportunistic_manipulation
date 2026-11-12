# Phase 3.7 — Dual-Graph Play and Hierarchical Tool-Conditioned World Models

Status: prospective execution instructions, not an implementation or results report. Written 2026-11-11. Execute immediately after Phase 3.6 closes, including its W36-GR extension. Do not interrupt, repurpose, or invalidate Phase 3.6 to start this phase.

Companion: [one-page methodology and validation plan](../../interesting_results/307/METHODOLOGY_AND_VALIDATION_37.md). Read repository [CLAUDE.md](../../CLAUDE.md) first. These instructions refine the research direction; they do not weaken the repository's physics, evidence, safety, or video requirements.

## 0. Mission, scope, and definition of success

Develop and test a task-agnostic, tool-conditioned hierarchical world model whose two temporal levels correspond to two exploration graphs and two planning levels. The target is improved **measured manipulation performance**, particularly stable support-face changes, not merely more visited graph nodes or lower average one-step prediction error.

The intended pipeline is:

```text
Geometry, tool attachment, and measured physical state
                      |
          Goal-free interaction collection
          /                               \
Fine dynamics graph                 Contact-primitive graph
reached states + tick edges          support/contact states + segment edges
          \                               /
       Shared, lineage-tracked trajectory dataset
          /                               \
L1: short-time physical dynamics     L2: primitive-conditioned macro dynamics
          \                               /
  Uncertainty-aware hierarchical MPC + kinematic feasibility
                      |
      Bounded, contact-feedback primitive execution
                      |
     New measured states, transitions, and model errors
```

The task goal enters planning and evaluation, **not a learned task-success, reward, or value head**. L2 predicts physical states and contact transitions after a primitive, not whether a particular benchmark task succeeds. The same frozen models must support reorientation, repositioning, and joint repose by changing the external goal cost.

The broader paper has three intended contributions:

1. A benchmark for opportunistic manipulation with held everyday tools and environmental contacts.
2. Cross-tool, grasp- and fixture-conditioned physical dynamics learned through structured play.
3. Dynamics-based planning and downstream tool/grasp selection, including category-specific and general-purpose configurations.

Phase 3.7 supplies a technical hypothesis for contributions 2–3. It does not establish novelty or performance until the comparisons below support them. The user's latest message contained a literal `[Pasted Content 1831 chars]` placeholder without its text; the three contributions above are taken from the preceding conversation, not reconstructed from that missing text.

### Scope locks

- Current rigid-object tasks only: planar repositioning, yaw reorientation, support-face change, and full repose. Soft-bottom retrieval and additional task families belong to Phase 4.
- Zero or one fixture per evaluation scene; fixture top is 0–10 mm above the table. Height zero means no fixture, not a zero-thickness collision actor. Preserve the existing exclusions for geometrically thin lying-to-upright goals and report excluded counts.
- Select tool category/instance and grasp transform across candidate configurations. **Once selected, the tool-to-gripper transform is rigid and frozen for that episode.** Different trials and candidate grasps may use different transforms. Do not add grasp acquisition, in-gripper tool slippage, or a tool-retention prediction objective.
- Tool–object slip and object–support/fixture slip remain essential physical variables. “Remove tool slip” does not mean deleting these contact dynamics.
- Preserve full tool collision geometry, kinematic pre-filtering, bounded navigation, orientation-first goal staging, edge/workspace risk, and settled-success verification where already validated. Revalidate their implementation rather than trusting historical labels.
- No tool/object-name-specific action rules, test-label tuning, teleportation to achieve a goal, privileged future simulation inside OURS, or unreported changes in friction/geometry.

### Initial execution envelope

Use the preceding conversation's **12-hour initial active-work budget** as the first reporting checkpoint, starting only after validated Phase 3.6 closure. This is an execution allocation, not a promise that every comparison finishes overnight. Log wall-clock time, active worker/GPU time, suspension gaps, and remaining allocation separately. A reboot/resume must not silently reset the allocation. Longer work requires an explicit extension; preserve a resumable queue when time expires.

Prioritize a falsifiable small-scale result over an unfinished large experiment. “Good” means passing predeclared correctness, predictive-decision, and downstream performance gates, not producing an attractive clip. Document all proposed numeric gates below as prospective engineering decisions, never as previously measured facts.

## 1. Safe handoff from Phase 3.6

### 1.1 Closure contract

At startup inspect active jobs, queue manifests, immutable outputs, and:

- `docs/cross_effector_wm_3_6/CLAUDE_INSTRUCTIONS_36.md`, including its GR extension;
- `METHOD_36.md`, `REPORT_36.md`, `RESULTS_36.md`, `HANDOFF_36.md`, and `RUN_LOG_36.md`;
- the actual source/configuration/checkpoint hashes behind U, G0c, GR, and the selected Phase 3.6 controller;
- current repository changes and resource availability.

Do not interpret an idle GPU, missing PID, old timestamp, or queue `.done` marker as scientific completion. A laptop may have suspended, or a job may have failed. Phase 3.6 is closed only when its owner records a reconciled `complete` or `budget_closed_partial` handoff, with every required original/GR cell classified, artifacts/checkpoints durable, and no remaining Phase 3.6 writer on shared outputs. A partial closure must explicitly identify deferred work; it is not a successful completion claim. If closure is absent, finish/resume Phase 3.6 under its instructions before starting Phase 3.7 experiments.

At closure, create an immutable `PHASE36_HANDOFF.json` in the Phase 3.7 documentation directory containing source-document hashes, selected checkpoint/controller IDs, completed/pending denominators, active-job reconciliation, closure reason, and timestamp. This is a new handoff record to implement, not a file assumed to exist today.

### 1.2 Isolation

Use additive Phase 3.7 modules, configuration flags, output roots, and queue entries. Do not edit active Phase 3.6 scripts or overwrite its checkpoints, datasets, manifests, reports, or videos. Before changing a shared module, preserve its old code path and add a regression check that disabling Phase 3.7 reproduces the baseline. Record a source diff/hash for dirty worktrees; never commit unrelated user changes.

Use these phase-local locations, adapting filenames to repository conventions without creating competing sources of truth:

```text
docs/cross_effector_wm_3_7/   plan, method, frozen manifests, results, failures, handoff
scripts/v37/                resumable driver and experiment entry points
results/phase_3_7/           immutable runs, datasets, checkpoints, tables, render inputs
interesting_results/307/    paper-style artifact, methodology, videos, reproduction index
```

Implement one documented driver supporting `--resume`, `--after-phase36`, `--stop-after-cell`, and `--dry-run`, or equivalent existing queue functionality. These are requirements for the implementation, not commands already installed by this instruction file. The same Claude session should continue into Phase 3.7 after closure; on a new session, the driver must reconcile the handoff before work. A Markdown file alone does not schedule execution on a sleeping or closed machine.

## 2. Starting-point audit: identify the actual bottleneck

Before adding model complexity, audit representative Phase 3.6 failures and make a short causal table:

| Failure source | Necessary diagnostic | Correct response |
|---|---|---|
| Useful action absent | Common candidate pool scored by privileged simulator on a small probe | Improve proposal coverage or primitive repertoire, not predictor size |
| Reachability/collision | IK walk and full-geometry sweep rejection logs | Correct feasibility and navigation |
| Contact execution | Predicted pivot exists, but measured contact is lost or slides | Improve feedback executor and collect its trajectories |
| Short-sighted ranking | Preparatory primitive loses immediately but enables later progress | Test macro composition and longer-horizon planning |
| Incorrect physical prediction | Frozen-candidate ranking/regret and contact-window errors | Improve data/model/uncertainty handling |
| Metric/accounting | Brief orientation crossing, duplicate or incomplete trials | Correct evaluation; do not report apparent gains |

Resolve discrepancies between current method prose and `_wm_cost`: in particular whether goal error uses the minimum along a horizon or the terminal state, how dwell is handled, and whether edge risk concerns the physical table, reachable workspace, or an artificial loss boundary. Preserve the historical baseline exactly; apply any corrected scoring to all matched new arms and label it separately.

Read/reuse the relevant Phase 2.13/2.14 graph collection, Phase 3.5 contact feedback/navigation probes, Phase 3.6 GR restore implementation, current WM interfaces, and the established video pipeline. Record what is retained, adapted, rejected, or unverified. Do not assume an earlier feature worked because it has a name.

## 3. State, action, and data contracts

### 3.1 Physical conditioning

Let `c = (tool geometry, attachment T_GT, object geometry, fixture geometry/pose, declared physical parameters)`. Define `T_GT` unambiguously using the repository's transform convention and test it. Geometry-conditioned sharing is primary; category labels are for stratification/selection constraints or an explicitly labeled semantic-input ablation. Do not use a category ID as a shortcut to memorized actions.

The physical state/history `x_t` must contain enough information to predict and compose contact interaction:

- object SE(3) pose and linear/angular velocity;
- gripper/tool pose, relevant robot configuration/velocity, and controller state needed for reachability and execution;
- tool–object, object–table, object–fixture, and prohibited tool–fixture contact summaries as available;
- support-face/edge descriptors, contact positions/normals, measured relative motion, contact persistence, and force/impulse summaries with explicit units;
- scene/workspace relations and a short observation history if instantaneous state is insufficient.

Use one declared observable interface across learned baselines. Current simulator contact measurements are privileged relative to most real robots: label them **simulated contact feedback** and do not claim deployed tactile sensing. Keep unavailable friction/mass hidden or disclose identical access for all arms. Normalize only on training data. Use valid SO(3) parameterizations/geodesic errors; never average incompatible quaternion signs or opposite tipping modes as if they were ordinary vectors.

### 3.2 Actions and primitives

L1 action `a_t` is the actual controller command applied at a control tick. Record frequency, substeps, saturation, and command frame.

L2 action `u = (primitive_id, continuous parameters, maximum duration, executor_version)` is a **closed-loop physical operation**. Parameters may specify a local contact point, desired normal force, arc/pivot displacement, insertion depth, or release condition. These are action parameters, not the benchmark's final success label.

The macro predictor sees the starting physical state and `u`. It must not require the future realized feedback-action sequence at inference. That sequence is an output of execution, unavailable before choosing `u`. Store it for L1 training and diagnostics, but do not leak it into L2 conditioning.

### 3.3 Required records

Each segment records context/hash, independent root episode, parent snapshot, branch ancestry, restore ID, start/end state, time-aligned tick observations/actions, primitive parameters, controller version, milestone states, realized duration, termination reason, validity, and source run. Failure/abort/truncation are separate labels. Preserve both successful physical transitions and failures.

Record enough terminal robot/tool state to compose the next primitive. An object pose plus a contact-mode label is insufficient: it can otherwise imply a feasible continuation while leaving the tool behind the object or the arm in an unreachable configuration. If a reduced macro state cannot support faithful composition, restrict the claim and use it only for one-primitive ranking until repaired.

## 4. Exactly two linked graphs

### 4.1 Fine dynamics graph `G_dyn`

Nodes index physically reached states, state summaries, context-compatible simulator snapshots, visit counts, and restoration validity. Directed edges are executed tick/short-chunk transitions with the true action sequence, elapsed time, contact events, model residuals, and dataset references.

Deduplication may use normalized pose, velocity, relative contact geometry, and support descriptors, but must not merge distinct contexts or erase sliding-versus-sticking differences. Retain the original states behind a merged node. Never add an edge connecting a pre-reset state to a restored state.

Global reset sampling can revisit **any compatible validated archived node**, not just the best child of the last branch. This is the Phase 3.6 GR principle. A reset must restore the same tool, grasp, object, fixture, physics, robot, and controller context. Transfer across contexts belongs in the learned model, not in physically incompatible snapshot transplantation.

### 4.2 Contact-primitive graph `G_prim`

Nodes represent a physical contact/support abstraction with local continuous descriptors: for example free approach, tool contact with table-supported sliding, object–fixture contact, sticking/pivoting, unstable rotation, and settled support. Use geometry/kinematics and contact evidence with hysteresis, rather than tool names or task labels. Support-face identity should have a geometric representation that remains meaningful across objects.

Edges correspond to **executed complete primitive segments**, including approach, contact establishment, pivot, release, settling, recovery, and failed transitions. Attach start/end node IDs, primitive parameters, state/duration distributions, controller version, count, uncertainty, and trajectory references.

The graph becomes learned through the shared macro model's conditional predictions of next physical states and modes. Initialize topology from observations; allow additional model-proposed edges with uncertainty/validation status. Distinguish `observed`, `predicted`, and `invalidated` edges in code, logs, and visualizations. Do not call a hand-written list of modes a learned transition graph. No GNN is required unless it adds measurable value.

### 4.3 Cross-level correspondence

Implement an explicit abstraction `phi(x) -> contact/support descriptor` and a segment mapping from a path in `G_dyn` to an edge in `G_prim`. Each macro edge must resolve to its exact fine-scale transitions; every training segment must have consistent timestamps and endpoints. Conversely, selecting an under-covered macro edge must retrieve compatible source snapshots in `G_dyn` for collection.

The planner uses learned state/mode transitions to search `G_prim`, then refines the first edge using L1 and feasibility checks. It does not merely visualize a graph while planning with unrelated code. Include a test that changing/removing the graph changes the search trace on a controlled case while leaving the underlying candidate pool fixed.

For held-out contexts, construct local predicted graph edges from observed state/geometry and the learned model. Do not require an exact training snapshot for every new object. Separate empirical archive lookup from model generalization.

### 4.4 Concrete collection example

Start at archived `s1`. Execute four budget-charged branches yielding `s2` (sliding), `s3` (fixture contact), `s4` (brief pivot then slip), and `s5` (settled face change). Save the tick paths and macro edges, including failure at `s4`.

The next round need not continue from `s5`: it may reset to `s3`, or to an older compatible `s17`, because the fixture-contact→pivot edge is uncertain or under-covered. Execute parameter perturbations there, producing matched pivot/stall/slip transitions. Later, revisit `s5` to collect release/refinement continuations. Collect all branches and charge their simulation time, not only the chosen continuation. No final task-success reward is needed to recognize these physical transitions.

## 5. Collection protocol: matched, diverse, and useful

### 5.1 Seed a usable physical repertoire

First implement/validate a bounded feedback executor on a development set, then collect complete contact-establishment→rotation→release→settling segments. Successful transitions may be initialized by geometry-based contact teachers; disclose this prior. Do not spend the whole budget training on near-universal failures. Conversely, do not discard failures or train only on teacher successes.

If no repeatable pivot exists in a configuration, diagnose force direction, low-stop geometry, action reachability, and support slip. A 10-mm fixture cannot be assumed to behave like a tall wall. Do not restore tall fixtures or alter friction to rescue the score. Lever/wedge is conditional on valid thin/non-convex collision geometry and real insertion clearance; no hidden gap creation.

### 5.2 Required collector arms

| Arm | Reset/continuation | Primitive proposals |
|---|---|---|
| `U37` | Uniform continuation among the current executed children | Shared proposal distribution |
| `G0c37` | Local best-child continuation, inherited definition audited | Shared proposal distribution |
| `GR37` | Global diverse resets indexed by fine-state archive only | Shared proposal distribution |
| `DG37` | Global resets jointly targeting fine-state diversity and under-covered macro transitions | Shared proposal distribution |

For the initial clean comparison, match contexts, root seeds, candidate/proposal distribution, branching factor, teacher-seed pool, charged simulation ticks, and data preprocessing. If an older GR variant also changed the branch proposer, do not call it a reset-only comparison. A subsequent `DG37+adaptive-proposals` arm may change proposal bias, but its gain must be reported separately.

A practical initial reset mixture is 20% fresh/uniform eligible starts, 30% inverse-visit fine-state coverage, 30% rare/under-covered macro-edge sources, and 20% model disagreement/error-boundary sources. This is a proposed default, not a proven optimum; freeze after a pilot. Keep a nonzero broad-coverage component and cap repeated visits to irrecoverable traps. Normalize component scores within compatible contexts and log the realized selection probabilities.

Use uncertainty to seek **informative controllable transitions**, not just high-noise states or inevitable object loss. After bootstrapping, target sliding/pivot boundaries, contact-loss/reacquisition, fixture-contact establishment, and paired successful/failed physical transitions. Include on-policy MPC states under training/development goals, with no benchmark goal labels supplied to the model and no test-state collection.

### 5.3 Training rounds and accounting

Run at least a seed round and one closed feedback round if resources allow:

1. Collect a shared broad seed dataset and validate snapshots/segment labels.
2. Train provisional L1/L2 models and evaluate on a fixed development probe.
3. Freeze a collector checkpoint; acquire equal-budget U/GR/DG increments, retaining all outcomes.
4. Retrain/fine-tune matched models with the same old:new data ratio.
5. Measure whether extra contact coverage improves transition prediction, candidate ranking, and control.

Report simulated ticks/seconds, all branch actions, settle/recovery actions, teacher acquisition, number of independent roots, resets/rejections, restore overhead, wall time, and unique transitions. Treat reuse of old data identically across matched arms. Do not count correlated branches as independent episodes for uncertainty intervals. Compare common-budget prefixes if an arm is incomplete.

### 5.4 Restore and leakage gates

Save/restore robot, object, controller integrators, RNG states, and simulator state supported by the engine. Test a short deterministic replay and contact consistency after restoration; document unavailable physics caches and tolerances. At least 95% valid restores on a predeclared mixed snapshot probe is the proposed collection gate, with **all invalid restores excluded regardless of rate**. If transient restores are unreliable, restrict to validated stable nodes and disclose the restriction.

Split by independent ancestry/root, plus the intended object/tool/grasp holdout. All descendants of a restored root stay in one split even when stored in different files. Hashing a new filename is not an adequate split for reset-based collection. Maintain a versioned lineage index and a leakage test. Never train on reset discontinuities or terminal padding as real motion.

## 6. Hierarchical physical world models

### 6.1 L1: short-horizon dynamics

Learn `p_theta(x_(t+1) | history_t, a_t, c)` at the real control tick. Reuse a validated geometry encoder and contact-relative features. Train one-step and short free-running/multi-step objectives using observed data; retain non-motion/contact-free samples. Log pose, velocity, contact, and calibration losses separately, not just an aggregate scalar.

### 6.2 L2: primitive-conditioned macro dynamics

Learn:

```text
p_psi(x_end, milestone_states, duration, next_contact_mode, termination_reason
      | history_start, primitive_id, parameters, duration_budget, c, executor_version)
```

Predict the endpoint **including release/settle when the primitive defines it**. Intermediate milestones help distinguish fixture establishment, actual pivot, and collapse after rotation. Use masks and explicit duration/termination handling for variable-length segments. An abort is observed data; an external interruption is censored, not a fabricated primitive failure or completed endpoint.

No task-success/drop classifier, goal-conditioned value, or learned terminal reward is required. Object loss, workspace violation, force-limit violation, and final goal error can be computed from sampled physical trajectories and externally specified constraints. Predicting physical contact modes or termination events is permitted and is not a task-success head.

Train L2 first on actual executor segments. Add cross-scale consistency only where action sequences, durations, controller versions, and measured endpoints match. Do not supervise a closed-loop macro endpoint against an arbitrary open-loop L1 rollout as if they were equivalent. Prevent consistency loss from overpowering physical supervision or merely propagating L1 bias.

Log error versus primitive duration and composition depth. Test two consecutive primitives with measured intermediate states and then fully imagined intermediate states; the difference isolates compounding/closure error. A macro model that only works with teacher-forced intermediate state does not establish hierarchical planning.

### 6.3 Model family A: probabilistic ensemble MLP

Start with 5 independent members if memory allows, using separate initialization and bootstrap sampling by trajectory root. Use the same geometry/history representation as the diffusion comparison. Predict continuous physical-state distributions and physical mode/termination outputs; a mixture head is optional if justified by multimodality and disclosed as a separate capacity choice.

Use particle rollouts rather than propagating only an ensemble mean. Keep model identity coherent along a particle trajectory for the primary uncertainty propagation, and record any resampling scheme. Estimate:

```text
between-model variance = variance across member conditional means
within-model variance  = average member conditional predictive variance
```

These are epistemic and aleatoric **proxies**, respectively, not automatically calibrated truths. In deterministic simulation, within-model spread may reflect omitted state or injected parameter variation rather than intrinsic randomness. Validate calibration and error–uncertainty association before using uncertainty as a safety guarantee. PETS motivates this ensemble/particle foundation [R1].

### 6.4 Model family B: conditional diffusion dynamics

Implement a compact state/trajectory diffusion predictor, conditioned on the same state/history, geometry, primitive/action, and duration inputs. Predict physical trajectories/endpoints, not an action-only diffusion policy mislabeled as a world model. PlayPolicy/DSP uses a learned play prior and action-conditioned world model; D-MPC also separates proposal and dynamics models [R2–R3].

For the first architecture comparison, **keep action proposals identical** and replace only the predictor. Start by replacing L2 while freezing a common L1: this is an honest macro-architecture comparison, not a claim that both entire hierarchies were replaced. If it passes, add a diffusion L1/chunk model to compare full hierarchies. A trajectory diffusion implementation without independent timestep noising/causal conditioning is not an exact Diffusion Forcing reproduction; name it accurately.

Use an efficient conditional temporal backbone with measured memory/latency, train-time noise schedule, fixed inference schedule, masks, and valid rotation decoding. Start small enough for the actual GPU; evaluate a limited predeclared denoising-step sweep on development data. Do not download/train a large visual foundation model for this state-space experiment.

Multiple samples from one diffusion model estimate predictive diversity, **not epistemic uncertainty**. If affordable, train 2–3 independently initialized/bootstrapped diffusion models to estimate between-model uncertainty. Otherwise label the uncertainty as total predictive spread and report that its decomposition is unavailable. Do not pretend equal epistemic treatment without an ensemble.

For both families, score each sampled physical future before aggregation. Do not average left/right tipping into a physically impossible mean trajectory, and never select the most favorable stochastic sample as the expected result of an action. Tail-risk estimates with few particles are noisy; report particle counts and sensitivity.

### 6.5 Fair architecture protocol

Freeze datasets/splits, conditioning information, normalization, executor version, physical horizon, candidate sets, and scoring for the predictor comparison. If diffusion sees temporal history, give the MLP a matched history encoder/input. Report parameter counts, training time/GPU-hours, tuning trials, sample count, peak memory, planning latency, and throughput. Equal gradient steps alone are not equal compute.

Provide two views: equal candidate/particle evaluation budget, and matched decision-time budget. An accurate predictor that evaluates far fewer candidates may lose in real control; that is a result, not a reason to hide latency. Use paired seeds and preferably at least two training seeds after the initial pilot; label a single-seed result preliminary.

## 7. Contact-feedback executor: bounded and measurable

Keep free-space navigation separate from contact execution. Reuse ordinary collision-checked navigation; do not let an independent tipping skill spend the episode repeatedly searching for its pre-pose.

Implement a bounded state machine with measured transitions:

1. **Approach:** IK/geometry-valid motion toward a contact neighborhood; accumulate navigation time across candidate retries.
2. **Acquire:** search over a bounded local range until the intended tool–object/contact pair is measured; reject unintended fixture collision.
3. **Establish support:** move toward a physically valid table/fixture pivot; verify contact persistence and relative slip instead of assuming a commanded pose establishes it.
4. **Regulate:** control normal force/compliance within simulator-validated limits, with saturation and anti-windup where applicable.
5. **Rotate/translate:** advance commanded arc/progress using measured object motion; pause/reduce preload when motion stalls, and distinguish sliding from pivoting using contact-relative motion.
6. **Recover or abort:** bounded recontact/reposition attempts after contact loss, support slip, excessive force, or unreachable continuation. Repeated identical failures return immediately to MPC.
7. **Release and settle:** withdraw without undoing the transition; measure support, velocity, and dwell. Then replan yaw/position refinement if needed.

Contact-feedback pivot control itself is not claimed as novel; related contact-mode control and contact-guided planning already exist [R6–R8]. Its role here is to make primitive-conditioned learned dynamics and composition physically meaningful.

Expose per-primitive navigation/contact/recovery budgets and an episode-wide navigation ledger. Switching candidates must not reset exhausted budgets. Respect remaining episode time before beginning a long primitive. Log desired/measured force, pivot evidence, object rotation, slip, lost/recovered contact, and termination reason.

Minimum repertoire: reachable push/slide, acquire/maintain contact, fixture- or table-assisted pivot where valid, release/settle, and bounded recovery. Add lever/wedge only after geometry/insertion tests pass; do not block the core experiment on a new skill family. Include fixture-free direct actions; a hard-coded fixture sequence is not hierarchical model-based planning.

## 8. Hierarchical MPC and tool/grasp selection

### 8.1 High-level search

From measured state, build/update the local contact-primitive graph using observed edges and L2 predictions conditioned on the current configuration. Search a bounded beam over primitive sequences, initially depth 2 and then 3–4 only after composition validation. The graph supplies candidate contact transitions, not predetermined task success.

Evaluate full sampled physical futures, duration, terminal goal error, workspace/edge violations, excessive contact, and uncertainty. Preparatory motions may temporarily increase goal error. Reject impossible kinematic/geometry transitions, but do not prune an unfamiliar edge solely because it has few training visits. Keep a bounded exploratory/fallback proposal path and explicit predicted-edge risk.

An initial score family is:

```text
J(sequence) = E[C_goal(terminal settled physical state)]
            + lambda_time * E[elapsed physical time]
            + lambda_violation * E[physical constraint cost]
            + lambda_tail * CVaR_alpha(physical loss)
            + lambda_epi * accumulated epistemic proxy.
```

Define every term's units, normalization, tail direction, aggregation horizon, and weights in the frozen config. Include an uncertainty-neutral ablation. Avoid double counting the same risk in multiple penalties without a sensitivity check. Accumulate risk across the sequence; a safe endpoint does not erase an earlier table-edge excursion. If using chance constraints, calibrate their probabilities on held-out development data and label empirical rather than guaranteed safety.

### 8.2 Low-level refinement and execution

Refine parameters of the first macro edge with L1, the same geometry-informed proposal pool, and the validated kinematic filter. The inherited 24 WM candidates plus up to 232 extra pre-filter proposals are starting budgets, not a guarantee of 256 feasible actions. Log proposal counts, each rejection reason, and actual WM evaluations.

Refinement must remain compatible with the L2 primitive/controller definition. If parameters change materially, re-evaluate the macro prediction; do not choose arbitrary L1 commands that invalidate the selected macro edge. Execute only a bounded prefix/primitive phase, observe real contacts/state, and replan at mode changes, stalls, major uncertainty, or normal decision boundaries. No imagined future state may be evaluated by secretly advancing the real simulator in OURS.

When L1 imagines a feedback-controlled prefix, compute future commands from predicted observations and a copied executor state, not from future simulator measurements. If the predictor cannot support that feedback simulation, use a short declared open-loop refinement approximation and measure its mismatch against real execution; do not describe it as a faithful closed-loop rollout.

For joint repose, preserve orientation-first staging and hysteresis as a common inherited heuristic across matched arms. After a face change: settle, identify support, refine yaw, then position, returning to orientation if needed. This staging is distinct from the learned two-timescale hierarchy and requires its own label.

### 8.3 Long-flat-horizon control

Compare hierarchy with a single-level planner whose search also contains **multiple primitive/action segments** and spans the same physical duration. Merely repeating one action for longer is not a fair long-horizon baseline. Sweep a small set of feasible tick horizons and report latency/drift; do not assume increasing 40 ticks to 80/160 is affordable or valid without measurement. Evaluate at equal compute as well as equal physical horizon.

### 8.4 Downstream configuration selection

After freezing the inner controller, evaluate:

- **Given configuration:** tool and grasp supplied; test control quality alone.
- **Universal fixed:** one tool/grasp chosen on development tasks spanning categories, then frozen.
- **Category-specific fixed:** one tool/grasp per declared object category, chosen only on its development tasks.
- **Task/state-adaptive WM selection:** score the same allowed configurations through the hierarchical physical model, then execute the best feasible configuration.
- **Controls:** random feasible, geometry-only ranking, and the best eligible Phase 3.6 selector; privileged exhaustive/limited simulator ranking only on a small diagnostic subset.

Separate category-only, grasp-only, and joint tool–grasp choices where useful. Report candidate-category, instance, and grasp counts separately. Use the same inner controller and setup assumptions; no runtime tool swap/regrasp unless explicitly a different experiment. Universal/category-fixed selection may use development success to establish a baseline, but OURS does not learn a task-success classifier.

Fixture layout is fixed for the primary selection comparison. A later fixture-choice arm can choose among the same admissible 0–10 mm layouts, with setup/search cost disclosed. Do not claim fixture co-optimization from a fixed-layout experiment. Rank by expected/worst-tail physical goal cost over common development tasks for general-purpose selection; do not conflate per-task adaptive selection with a single universal tool.

## 9. Baselines and ablations: isolate the contribution

Use the following prioritized matrix, not an unbounded Cartesian product. Each row needs a readable name, precise observation/proposal/predictor/executor definition, provenance, and implementation status.

| Priority | Comparator | What it isolates |
|---|---|---|
| P0 | Frozen Phase 3.6 best verified method | Real improvement over the existing system; historical pipeline retained unchanged |
| P0 | Matched-data flat ensemble WM + inherited executor | Data/model changes without hierarchy or new contact feedback |
| P0 | Matched-data flat ensemble WM + contact feedback | Executor benefit before adding macro dynamics |
| P0 | OURS-HMLP: dual-graph data + two-level ensemble WM + graph MPC + contact feedback | Primary full proposed method |
| P0 | OURS-HDIFF-M: same pipeline, diffusion macro model, common L1 | Controlled macro architecture comparison |
| P0 | Flat longer-horizon MPC + contact feedback | Whether hierarchy beats simply looking farther ahead |
| P1 | Generic temporal hierarchy, no explicit contact graph | Contact abstraction/search beyond temporal decomposition; HWM-inspired state-space adaptation |
| P1 | OURS without uncertainty-aware collection/planning, separately toggled | Informative data acquisition versus conservative control effects |
| P1 | U37 vs GR37 vs DG37, fixed predictor/controller | Fine-state coverage versus explicit macro-transition coverage |
| P1 | Bare gripper/tool × no fixture/one low fixture | Embodiment and environmental-contact contribution |
| P1 | Random/geometry/common-candidate simulator rankers | Proposal quality versus WM ranking; simulator is privileged |
| P2 | Full diffusion L1+L2; play-prior diffusion proposal arm | Whole-model architecture and proposal-prior extensions, separately attributed |
| P2 | Geometry/contact-mode search with analytic/quasistatic local prediction | Mechanics-based alternative inspired by CMGMP/HiDex, if a valid adapter is feasible |

The smallest decisive core is the P0 chain plus one clean collection comparison and one uncertainty ablation on a fixed probe. Do not run every P1/P2 arm over the whole library before the primary gate passes. Keep important incomplete comparisons explicitly pending.

### Literature-grounded controls, without pretending full reproduction

- **PETS-style control:** use probabilistic ensembles and trajectory sampling in flat MPC [R1]. Match observations/data/actions to OURS and state this adaptation; do not import PETS's original reported score as a benchmark here.
- **PlayPolicy/DSP-inspired diffusion control:** use action-conditioned diffusion prediction with common proposals for the architecture comparison [R2]. If adding a learned play prior, train it on the same goal-free collection and evaluate it as a separate proposer experiment. This is not an exact human-play/visual/in-hand reproduction.
- **D-MPC-inspired control:** a flat multi-step diffusion predictor with a separately learned multi-step proposal prior, if budget permits [R3]. The predictor-only comparison is not the full D-MPC algorithm; keep those names distinct.
- **HWM-inspired hierarchy:** predict physical states over short and long temporal scales and let coarse predictions guide lower-level planning, without an explicit contact graph [R4]. Match macro action/observation capacity or disclose differences. H-JEPA is additional relevant hierarchy literature, not a baseline claimed reproduced without implementation [R5].
- **Contact-mechanics control:** use a limited, clearly named adapter motivated by contact-mode search/control [R6–R8]. If full prerequisites are unavailable, report a related-work comparison and a reduced baseline honestly; do not label a hand-written sequence “CMGMP reproduced.”

Do not spend the initial budget training an unrelated large task-reward policy solely to add a fashionable baseline. A new task-conditioned RL baseline can be a later benchmark supplement, but it does not answer the task-agnostic world-model question cleanly. “Related state-of-the-art method” is not a claim of state-of-the-art performance on this benchmark.

## 10. Validation ladder and promotion gates

Freeze manifests, hypotheses, primary comparisons, and stopping rules **before inspecting their outcomes**. Engineering development gates are not confirmatory hypothesis tests.

### Gate A — implementation and physical integrity

Pass transform/attachment invariance, 0–10 mm fixture checks, contact units, valid rotations, reset lineage/split tests, cross-graph segment consistency, endpoint/duration masks, model conditioning leakage, collision/IK regression, force budget, and success/dwell accounting tests. Demonstrate a small interrupted/resumed run with no duplicate trial counts or lost completed records.

On a predeclared 24–48-case diverse contact probe, demonstrate that at least one legal fixture-assisted and one fixture-free manipulation sequence are executable where geometry permits. Record all cases, not just those two clips. If the primitive never generates repeatable physical transitions, repair/limit the executor before expensive training; do not compensate with graph sampling alone.

### Gate B — prediction, composition, and decision relevance

Use a fixed held-out probe of contact-free, sliding, sticking, pivot/slip boundary, release, and settling segments, with failures and non-motion included. Compare no-motion, flat L1, macro MLP, and macro diffusion using:

- one-step and free-running pose/velocity error; SO(3) error and endpoint error;
- primitive endpoint, milestone, duration, and multi-primitive composition error;
- contact transition precision/recall, physical support-change accuracy, and confusion matrices;
- calibration/coverage and error–uncertainty association, stratified by mode/context;
- distributional sample scores such as energy score where appropriate; no fictitious exact diffusion likelihood;
- same-candidate ranking correlation/regret against diagnostic actual executions;
- inference latency, memory, and candidates evaluated per decision.

Proposed promotion rule: correctness passes; at least one macro model improves a predeclared rare-transition endpoint metric or candidate-ranking regret by at least 10% relative to the matched flat baseline, with no material broad-state collapse; and fully imagined two-primitive composition beats the corresponding L1 composition on that metric. Freeze the primary metric/scales before testing. Report confidence intervals and seed count; small probes provide engineering evidence, not proof of general superiority. If this gate fails, diagnose data/closure/aliasing rather than run the large benchmark.

### Gate C — 6 tools × 4 grasps × 6 targets × fixture/no fixture smoke

Start with a balanced 48-trial paired prefix, then expand to a **288-configuration smoke manifest** if stable. Select six tool categories/instances with contrasting geometries and four valid distinct grasps each, plus six target categories with representative instances. If catalog semantics or available grasps differ, publish the realized counts and adapt before freezing, not after observing failures.

288 is the configuration count `6×4×6×2`, **not** the total after multiplying task types, seeds, architectures, or baselines. Assign balanced task strata across configurations; include face changes, yaw, position, and joint repose without claiming every task is tested for every configuration. Use additional fixed seeds if budget permits, and publish the exact episode count.

All methods share starts/goals/physical constraints/time budgets. The primary downstream metric is stable task success; face-change completion with settled support is a separate diagnostic. Record object loss, excessive force, contact loss, fixture jamming, planner/nav time, and post-tip residual errors.

Proposed large-scale promotion gate on the completed smoke manifest:

- at least +10 percentage points stable success on the face-change stratum against the matched-data flat/contact-feedback baseline;
- no more than 5 percentage points regression on overall success or increase in object-loss rate;
- a useful improvement over the frozen Phase 3.6 method on the same smoke tasks, with the reason attributable through the P0 chain;
- no integrity failure, unacceptable planning latency, or benefit confined to one tool/object pair.

Report paired confidence intervals and counts even if they are wide. These bars are practical launch criteria, not significance claims. If improvement is smaller/uncertain, repeat the same predeclared development probe or run a targeted diagnostic; do not launch the full library automatically. Negative results must remain visible. Do not change the gate after seeing results without labeling a new development round and preserving the old result.

### Gate D — largest valid benchmark, only after promotion

Audit the largest existing catalog. Phase 3.6 documents approximately 47 usable tool instances, 170 grasp configurations, and 36 target instances; these are starting references, **not automatically category counts or guaranteed current sizes**. Inventory actual categories, instances, grasps, excluded geometries, and fixture layouts. Do not mistake the 32 play contexts for full-library training coverage.

Use a deterministic balanced incomplete design spanning the valid library, not an exhaustive product. Include newly frozen tasks/seeds for a genuinely untouched test and explicit held-out grasp/instance/category strata. Any Phase 3.6 suite used for design is now development/previously evaluated, not untouched. Keep the same physical task filters and publish exact denominators.

Evaluate the promoted model, frozen Phase 3.6, matched flat/contact-feedback baseline, and strongest architecture alternative on a common paired core. Run targeted hierarchy/uncertainty/collection ablations on a predeclared broad subset. Then freeze the inner controller and execute universal/category/adaptive tool–grasp selection on disjoint deployment tasks. Include bare-gripper/fixture factorial comparisons on paired starts. Report library scoring coverage separately from configurations actually executed.

Use paired differences and uncertainty intervals clustered at independent task/context/root as appropriate. Report macro-averages by category and micro-averages by trial, not just a favorable pooled rate. Distinguish success, failure, invalid setup, infrastructure failure, interrupted, and pending. A missing trial is not silently dropped from a published full-suite denominator.

## 11. Stop-anytime execution and resource policy

The laptop may suspend or close at any time. No computation continues while it sleeps unless an explicitly authorized external worker exists. Do not change sleep settings, start remote machines, or upload data to avoid this limitation.

Implement an idempotent phase-local work ledger with deterministic cell/trial IDs and `pending/running/complete/failed/interrupted/invalid` states. Store outputs per completed trial/segment; atomically finalize manifests/checkpoints using temp files and rename, with durable flushing for critical metadata. Validate checksums and expected record counts before accepting completion. Quarantine a truncated trailing record instead of treating it as a valid sample.

Checkpoints must include model/optimizer/scheduler/AMP state, RNGs, training cursor/sampler state, dataset and split hashes, collector graph/archive index, worker task IDs, and the resource/budget ledger. Save on safe boundaries and at a bounded interval, initially no more than five minutes for training/collection where practical. Maintain a small rolling checkpoint set without deleting the only validated checkpoint.

Support graceful SIGINT/SIGTERM and a phase-local STOP sentinel: finish an atomic unit, checkpoint, stop launching work, and record the exact resume command. A hard kill may lose the current unfinished unit but must not corrupt completed work. Detect stale locks by validated ownership/heartbeat, not blindly deleting another phase's lock. Prevent duplicate drivers/workers.

Test graceful stop and a hard interruption on a disposable **Phase 3.7-owned** mini-run, then resume and compare manifests/results with an uninterrupted run. Never kill active Phase 3.6 jobs for this test. If exact mid-episode simulator restoration is unreliable, restart only that unfinished deterministic trial and disclose it; do not stitch incompatible partial trajectories.

Inspect CPU/RAM/GPU/disk before launching. Historical caps are ceilings, not allocations: at most 11 simulation workers and at least 14 GB free RAM where the existing guard requires it; reduce aggressively on the actual machine. Keep one GPU training job at a time unless measured headroom permits more. Disk headroom is a launch gate: forecast trajectory/checkpoint/video size, define a minimum free-space reserve, and stop new jobs before crossing it. Do not delete unrelated data or reduce video quality silently to free space. Prefer compact state logs, deduplicated snapshots, streamed rendering, and bounded checkpoint retention.

## 12. Evidence, videos, and artifact

Create/update the Phase 3.7 method, results, failures, run log, and handoff at least hourly. Refresh the local artifact after completed experiment cells, aiming for roughly 30-minute progress updates when useful. Every quantitative entry links to immutable run/trial IDs, source/config/data/checkpoint hashes, split, seed, and exact denominator. Label partial pages prominently. Do not present this instruction file as a results report.

Artifact home: `interesting_results/307/`, with a README index and the separate one-page methodology. Use existing repository artifact scripts/style, not a new external service. Publish externally only through already-authorized project workflow; otherwise produce a local, rebuildable page.

Required narrative: question → two-level method → paired main results → physical transition evidence → architecture/uncertainty comparison → collection/hierarchy ablations → tool/grasp selection → failures → reproduction.

### Required evidence galleries

1. Same-trial frozen Phase 3.6 / matched flat / OURS comparisons, including failures.
2. Successful and failed establish-contact→pivot→release→settle chains with measured mode/force timelines.
3. Paired perturbations around a pivot/slip boundary and contact-loss recovery.
4. WM imagined versus actual physical trajectories for MLP and diffusion, with identical candidate/initial state and timing; show multimodal predictions honestly.
5. Two-graph collection example: selected archived node, why selected, all executed branches, macro-edge update, and charged budget.
6. Hierarchical MPC trace: candidate primitive sequences, retained/pruned edges, physical predictions, risk/uncertainty, selected prefix, observed result, and replan.
7. Tool/grasp selection: common candidate set, chosen configuration, frozen attachment, and actual rollout; successes and ranking failures.

Keep full state/action/contact logs for every counted evaluation so videos remain rerenderable; retain online stochastic decisions and RNG/seed provenance. Render videos broadly across methods and strata, with a predeclared random evidence subset plus separately labeled curated examples. Do not let rendering starve the decisive experiments.

Follow all `CLAUDE.md` video rules: 1.0× simulation speed; native resolution; clean and contact-annotated versions; separate simulated tool–object and fixture–object forces; fixture force `N/A` when absent; scene on the left and current/goal pose/error sidebar on the right; physically correct depth-tested goal markers only for applicable positional goals; identical timing for paired styles.

Produce the main 3×3 mosaic when enough real episodes exist: six seen/training-stratum panels and three genuinely unseen-test panels, each with distinct episodes; first two thirds curated successes then one third failures; synchronized final-frame holds and 0.4-s white separators. Do not duplicate episodes, leave blank panels, or call development data unseen. If test promotion did not occur, provide a clearly labeled smaller development gallery rather than manufacturing a test mosaic. Copy all artifact videos/full-resolution panels into `307` without moving their sources. Stream render and split large videos at native quality rather than downscaling. Verify representative start/middle/end frames, labels, forces, goal conventions, and reported outcomes.

## 13. Suggested first 12 active hours

The schedule is a prioritization guide, not permission to skip gates or claim unfinished work.

| Active time | Work and required checkpoint |
|---|---|
| 0:00–0:45 | Validate Phase 3.6 closure; inventory failures/resources; freeze initial manifests and causal hypotheses. |
| 0:45–2:15 | Implement aligned graph/segment schema, bounded executor corrections, and resume/integrity tests; save first physical evidence. |
| 2:15–4:00 | Seed/paired collection and restore validation; establish useful physical transitions; freeze shared training/probe data. |
| 4:00–6:00 | Train ensemble L1/L2 and compact diffusion macro model; log calibration/composition/latency. Pipeline CPU analysis while one GPU trains. |
| 6:00–7:30 | Integrate depth-2 graph MPC; run same-candidate ranking and the 48-trial paired prefix. |
| 7:30–9:30 | Finish the 288-configuration smoke if early gates pass; run decisive executor/hierarchy/uncertainty comparisons. |
| 9:30–11:00 | If promotion passes, begin balanced large-scale core and configuration-selection subset; otherwise diagnose the failed gate and run one bounded corrective experiment. |
| 11:00–12:00 | Reconcile records, render/QA evidence, write honest method/results/limitations, save budget and exact resume commands. |

Do not delay the first model/control evidence to build an elaborate graph visualization. Do not let full diffusion L1, a large GNN, new insertion skills, policy distillation, or exhaustive selectors consume the core budget. If the minimal implementation takes longer, complete its evidence and leave later cells pending. If additional compute is authorized, finish paired seeds and untouched tests before adding more mechanisms.

## 14. Deliverables and decision report

Maintain at least:

- `PLAN_37.md`: hypotheses, priorities, frozen gates, resource allocation.
- `METHOD_37.md`: exact observable state, graphs, models, uncertainty, planner, executor, and changes since the previous checkpoint.
- `RESULTS_37.md` and machine-readable tables: counts, paired deltas, intervals, latency/data costs, complete/partial status.
- `FAILURES_37.md`: taxonomy, representative trial/video IDs, causal diagnosis, and next bounded experiment.
- `HANDOFF_37.md` and `RUN_LOG_37.md`: validated latest state, completed/pending cells, interrupted work, remaining budget, and tested resume commands.
- Frozen manifests/configs/data/model/source hashes; a literature-baseline adaptation table; stop/resume test evidence.
- `interesting_results/307/`: one-page methodology, local artifact/index, videos, full-resolution panels, and provenance README.

Answer these questions independently in the report:

1. Does dual-graph collection create more *useful and accurately learned* contact transitions at matched interaction cost?
2. Does L2 predict/combine physical primitive outcomes better than recursively unrolling L1?
3. Does contact feedback, rather than hierarchy alone, account for most control improvement?
4. Does uncertainty improve decisions/safety, and is it calibrated enough to justify its use?
5. Does diffusion outperform the ensemble in predictive decision quality or downstream control after latency is accounted for?
6. Does the same frozen physical WM support multiple goals and useful universal/category/adaptive tool–grasp selection?
7. What remains limited by action repertoire, geometry, low fixture height, state observability, or sim-to-real sensing?

Keep negative answers. If only the executor improves, say so. If graph coverage grows but ranking/control does not, say so. If the ensemble wins, use it as the promoted method; diffusion is a comparison, not a mandatory winner. If hierarchy fails to beat the matched flat controller, keep the verified flat controller and report the failed hierarchy hypothesis rather than relabeling it as a success.

## 15. Related work and defensible novelty

These are verified primary sources available when this plan was written. Read the relevant method/code before implementing an adapter; record version/date and deviations. Links support the methodological motivation, not unrun performance claims.

- **[R1] PETS — Deep Reinforcement Learning in a Handful of Trials using Probabilistic Dynamics Models** (2018). Probabilistic ensembles and trajectory sampling motivate the uncertainty-aware flat baseline and model family A. [Paper](https://arxiv.org/abs/1805.12114).
- **[R2] PlayPolicy: Dexterity from Supervised Play** (2026), Botao He et al. Human play initializes autonomous interaction and a planning proposal prior; a learned world model scores candidates. This motivates a diffusion/play comparator, with important differences in collection, embodiment, and representation. [Paper](https://arxiv.org/abs/2610.22340), [method text](https://arxiv.org/html/2610.22340v2), [project](https://play-policy.github.io/).
- **[R3] Diffusion Model Predictive Control (D-MPC)** (2024 preprint). Separates learned multi-step diffusion proposals and dynamics for online MPC. [Paper](https://arxiv.org/abs/2410.05364), [official research page](https://deepmind.google/research/publications/93097/).
- **[R4] Hierarchical Planning with Latent World Models (HWM)** (2026). Multi-timescale prediction and top-down planning without task-specific rewards motivate the generic hierarchy control. Our state/contact/primitive adaptation is not a reproduction of its visual architecture. [Paper](https://arxiv.org/abs/2604.03208), [project](https://kevinghst.github.io/HWM/).
- **[R5] H-JEPA: End-to-End Learning of Hierarchical World Models for Visual Planning** (2026). Hierarchical representations and temporal prediction further establish that reward-free hierarchical WMs themselves are not new. [Paper](https://arxiv.org/abs/2610.06805).
- **[R6] Contact Mode Guided Motion Planning for Quasidynamic Dexterous Manipulation in 3D (CMGMP)** (2022 version). Contact-mode-guided search already connects discrete contact switches and continuous rigid-body motion. [Paper](https://arxiv.org/abs/2105.14431).
- **[R7] Enhancing Dexterity in Robotic Manipulation via Hierarchical Contact Exploration (HiDex)** (2023 preprint / RA-L publication). Hierarchical contact search provides a mechanics-based comparison and limits claims that contact hierarchy alone is new. [Paper](https://arxiv.org/abs/2307.00383), [publication](https://doi.org/10.1109/LRA.2023.3333699).
- **[R8] Tactile-Driven Non-Prehensile Object Manipulation via Extrinsic Contact Mode Control** (2024). Contact-mode-aware pose/force control with a grasped object is directly relevant to the executor; do not claim its general idea as our invention. [Paper](https://arxiv.org/abs/2405.18214).
- **[R9] OmniReset: Emergent Dexterity via Diverse Resets and Large-Scale Reinforcement Learning** (ICLR 2026). Diverse initialization motivates exploration coverage; archived reached-state resets for supervised WM learning are an adaptation, not an exact reproduction of its RL system. [Proceedings](https://proceedings.iclr.cc/paper_files/paper/2026/hash/8e3e3488623d64c493a7f11cf1f2e49f-Abstract-Conference.html), [project](https://omnireset.github.io/).

The **candidate novelty** is the coordinated mechanism: reached-state and contact-primitive graphs share physical evidence, drive complementary exploration, and align with cross-tool micro/macro dynamics that support uncertainty-aware hierarchical planning and tool/grasp selection without task-success supervision. Establish this through matched graph, hierarchy, uncertainty, and configuration-selection experiments. Do not claim that ensembles, diffusion, resets, contact feedback, or hierarchical MPC are individually novel. Do not claim task-universal transfer, real-robot deployment, or state-of-the-art benchmark performance from this phase alone.
