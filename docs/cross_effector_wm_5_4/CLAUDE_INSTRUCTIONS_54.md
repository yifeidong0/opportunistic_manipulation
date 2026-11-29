# Phase 5.4 execution instructions — closing the on-policy world-model gap

Status at creation: planning only. Execute autonomously after reading `AGENTS.md`, `CLAUDE.md`, `skills/embodied-ai-paper-writer/SKILL.md`, and the experiment/figure playbooks referenced by that skill. Preserve all user changes and historical reports.

The user referred to this as the next Phase 5.3, but `docs/cross_effector_wm_5_3` and `results/phase_5_3` already contain a completed experiment. This work is therefore registered as **Phase 5.4**. Never overwrite Phase 5.3.

Use only these new paths for Phase 5.4 implementation and outputs:

- `scripts/v54/`
- `src/opportunistic_play/phase54/`
- `docs/cross_effector_wm_5_4/`
- `results/phase_5_4/`
- `interesting_results/54/`

Do not commit unless explicitly requested. All long jobs must be bounded, checkpointed, resumable, and safe to stop at any time.

---

## 1. Objective

Phase 5.4 asks whether the learned world model can close the large gap to privileged simulator ranking on a fixed screwdriver–box manipulation system.

The two primary outcomes are:

1. **Prediction:** reduce world-model error, especially on stable support-face changes and on states visited by closed-loop MPC.
2. **Control:** raise learned WM+MPC success toward the privileged simulator selector while keeping object loss low.

The phase must distinguish two ceilings:

- **Fixed-pool ceiling:** the Phase 5.3 candidate pool, kept unchanged for a controlled learned-selector comparison.
- **Full-pool ceiling:** an extended pool that includes a deployable edge-flip interface and post-flip refinement. Recompute the simulator oracle for this pool; do not compare a learned selector using one pool with an oracle using another.

Historical anchors under the Phase 5.2/5.3 fixed pool are:

- strongest learned closed loop: `WM-V12c`, 22/96 task successes, 62/96 stable face changes, 15 losses;
- privileged simulator selector: 53/96 task successes, 85/96 stable face changes, 1 loss;
- best recent offline DiT errors on the sealed set: 16.8 degrees overall and 54.6 degrees on face-change chunks;
- historical geometry-aware ensemble: 14.9 degrees overall, 55.9 degrees on face-change chunks, 6.5 degrees same-start regret.

Treat these as evidence and reproduction anchors, not as guaranteed values under the new fixture geometry.

### Research questions

1. Does on-policy dataset aggregation reduce prediction error and candidate-ranking regret on states actually visited by MPC?
2. Which representation changes—terminal macro dynamics, executor-matched conditioning, local contact geometry, multimodal prediction, and calibrated risk—translate offline prediction gains into closed-loop success?
3. How do data quantity and data composition affect offline prediction, on-policy prediction, and downstream success?
4. After closing the learned-selector gap, which candidate and execution limitations still separate the simulator selector from near-perfect success?

---

## 2. Fixed system and registered fixture

### 2.1 Tool, grasp, object, and start distribution

Use the existing Phase 5 fixed system:

- tool: YCB `043_phillips_screwdriver`;
- grasp: the verified rigid/frozen `g0` transform;
- target: `036_wood_block`, the long box approximately 1:1:2 in aspect ratio;
- one initial broad support face;
- nominal object pose inherited from Phase 5.2, with the registered small root jitter (approximately ±2 cm planar translation and ±10 degrees yaw);
- the exact same root state and goal for every paired controller comparison.

The rigid tool attachment remains frozen for a given grasp. There is no gripper-internal tool slip model.

### 2.2 Slender fixture

Keep the fixture at the registered Phase 5.2 planar position and yaw, but replace its wide cross-section with a slender rail:

- preserve planar centre `(x, y) = (0.09, 0.02) m` unless the audited Phase 5.2 registry stores a more precise value;
- preserve yaw = 90 degrees and length = 0.30 m;
- set full width approximately equal to full height;
- default registered cross-section: **10 mm wide × 10 mm high**;
- corresponding default half extents in the fixture-local frame: `[0.15, 0.005, 0.005] m`;
- set its vertical centre so the bottom is on the tabletop and the top is exactly 10 mm above it.

Create `results/phase_5_4/registry/layout54.json` containing exact dimensions, pose, coordinate convention, collision material, code hash, and rendered measurements. Produce top and oblique validation renders with metric annotations. Verify that the box can approach both long sides, that the fixture is not coincident with the table edge, and that the screwdriver can reach the intended pivot contacts.

Do not silently move the rail to make a primitive succeed. Any necessary pose repair must be registered as a separate development variant and must not replace the fixed confirmation layout.

### 2.3 Fixed physics

Keep environment physics fixed in this phase. Freeze and record:

- object and tool mass/density;
- table, object, tool, and fixture friction coefficients;
- restitution;
- damping;
- gravity;
- simulator timestep and substeps;
- contact solver settings;
- collision geometry/decomposition versions;
- robot controller gains and safety thresholds.

Write these values and hashes to `results/phase_5_4/registry/physics54.json`. No friction or mass randomization is allowed in training or evaluation. The only evaluation variation is the registered root pose and task goal.

---

## 3. Preserve a causal comparison

Before changing the model, reproduce the current baseline on the new rail using the Phase 5.3 candidate pool and controller. Call this `Base54`.

Every ablation must share:

- simulator and physics;
- root IDs and goals;
- primitive implementation unless that primitive is the ablated component;
- candidate pool and candidate seeds;
- episode limits;
- success thresholds;
- training split by root lineage;
- model capacity and optimization budget when the architecture is unchanged.

Use paired trials. Report mean ± standard error across seeds where applicable, exact denominators for success, paired bootstrap intervals for success differences, and paired sign/McNemar tests when meaningful.

Do not select a method on the final confirmation roots. Use development roots for decisions and open the sealed confirmation suite only after the configuration is frozen.

---

## 4. Play data: balanced physical modes, not repeated ordinary pushing

### 4.1 Dataset composition

Build a new Phase 5.4 dataset whose top-level collection groups are split evenly:

- **50% flip-route groups**;
- **50% planar groups**: yaw rotation and planar translation, balanced as evenly as feasible.

A flip-route group is not merely a primitive label. It must contain:

1. a reached or faithfully restored pre-contact state;
2. at least one verified tool/object contact;
3. one stable support-face-change branch when physically feasible;
4. matched nearby failures or controls that differ in contact point, direction, preload, duration, fixture gap, or overhang;
5. a settled endpoint label.

The three flip routes are:

- table pivot using frictional support at the tabletop;
- fixture pivot using the slender rail;
- table-edge flip after a safe transport-to-edge preparation.

Balance the flip-route groups across these three mechanisms. Adapt the collector weights to route deficits, but do not let an easy route consume the full flip half. Report both:

- allocated flip-route share;
- actual stable face-change share.

Never call a failed attempt a successful flip. If stable face changes do not reach the requested dataset share, continue targeted collection from verified pre-pivot roots, improve the teacher/executor, or report the shortfall explicitly.

The planar half must cover:

- clockwise and counter-clockwise yaw;
- short and long planar translations;
- contact at multiple tool and object patches;
- interactions with and without table/fixture support;
- matched no-motion and sliding controls near transition boundaries.

### 4.2 Avoid duplicate state–action pairs

Maintain a novelty registry over:

- source physical state;
- support/contact mode;
- primitive family and stage;
- object and tool contact patches;
- action direction, magnitude, and duration;
- fixture gap and table-edge overhang.

Do not re-execute a near-identical state–action pair unless it is an explicitly budgeted repeat for estimating stochasticity or replay divergence. Repeats must be separately labeled and excluded from coverage counts.

### 4.3 Required collectors

Collect at least the following matched sources:

1. `Uniform54`: uniform primitive/state continuation baseline;
2. `Graph54`: strongest Phase 5.3 graph/archive continuation reproduced on the new rail;
3. `Balanced54`: the 50/50 flip-versus-planar collector above;
4. `OnPolicy54`: DAgger-style augmentation described below.

Use equal charged simulator-tick budgets for the first three collectors. `OnPolicy54` receives a separately reported query budget because it branches multiple candidates from each archived MPC state.

---

## 5. A1 — DAgger-style on-policy dataset aggregation

This is the highest-priority ablation.

Start from `Base54` trained on `Balanced54`. Run WM+MPC on training roots only and archive decision-state snapshots. Prioritize states using a registered score combining:

\[
S(s)=
\lambda_n N(s)+
\lambda_u U(s)+
\lambda_r R_{\mathrm{oracle}}(s)+
\lambda_m B_{\mathrm{mode}}(s),
\]

where the terms denote state novelty, predictive uncertainty, simulator-measured online regret, and proximity to a contact-mode boundary.

At each admitted state, branch from the same simulator snapshot and execute:

- the candidate selected by the current WM;
- the WM top-k candidates;
- the privileged simulator-best candidate;
- one or more high-uncertainty candidates;
- candidates from different primitive families;
- one or two random candidates;
- local perturbations of contact patch, direction, preload, duration, gap, or overhang.

Store full trajectories, primitive parameters, controller phases, measured contacts, terminal settled states, losses, and candidate costs. Keep sibling groups intact across data splits.

Run three bounded aggregation rounds:

\[
D_0 \rightarrow WM_0 \rightarrow MPC_0 \rightarrow D_1
\rightarrow WM_1 \rightarrow MPC_1 \rightarrow D_2
\rightarrow WM_2.
\]

Compare:

- `A1-selected`: only the executed MPC choice is added;
- `A1-random`: selected choice plus random local branches;
- `A1-matched`: full matched counterfactual branching;
- `A1-matched-count`: `A1-matched` subsampled to the original transition count;
- `A1-full-count`: the complete aggregated dataset.

The matched-count control separates data composition from data quantity. Never collect DAgger data on sealed confirmation roots.

---

## 6. A2 — primitive-conditioned terminal dynamics

Retain the tick-level prediction target, but add a task-agnostic macro endpoint prediction:

\[
p(x_{\mathrm{settled}},m_{\mathrm{end}},T
\mid x_0, A),
\]

where `A` denotes the primitive and its parameters, not a task-success label.

Predict:

- settled object position and orientation;
- final support face;
- terminal contact mode;
- primitive duration;
- residual linear/angular velocity;
- object-loss probability.

Ablate:

- `A2-tick40`: current tick-40 target only;
- `A2-multi`: tick 10/20/40 targets;
- `A2-terminal`: tick targets plus terminal settled-state head;
- `A2-terminal-MPC`: MPC scores the terminal prediction;
- `A2-two-macro`: two-step macro lookahead over a small shortlisted set.

Keep this model task-agnostic: it predicts physical outcomes, not task success probabilities.

---

## 7. A3 — executor-matched conditioning

The current nominal-action contract dry-runs a controller against a frozen object and does not represent a feedback-driven composite primitive accurately. Replace or augment it with deployable primitive/controller tokens:

- primitive family and stage;
- contact target patch;
- approach direction;
- preload/force target;
- pivot axis and sign;
- requested arc angle;
- planned moment arm;
- release and termination conditions;
- recovery behavior;
- fixture gap and table-edge overhang;
- current executor phase.

Ablate:

- `A3-nominal`: existing nominal command sequence;
- `A3-primitive`: primitive/controller tokens only;
- `A3-hybrid`: nominal commands plus primitive/controller tokens;
- `A3-hybrid-terminal`: hybrid input plus the A2 terminal head.

Do not condition deployment on future measured commands or future simulator states. Those may be used only as an explicitly labeled privileged diagnostic.

### Edge-flip contract

Fix the previous `eflip5` incompatibility. Either:

1. expose a macro primitive token and terminal-outcome contract for the full feedback-driven edge-flip skill; or
2. decompose it into `align → transport-to-edge → establish-overhang → lift/flip → release/settle`, each with a valid pre-contact/executor contract and replanning boundary.

Do not fake a single fixed nominal trajectory for a state-dependent skill. Smoke-test the learned predictor and simulator selector on the same edge-flip proposals before admitting them to the full candidate pool.

---

## 8. A4 — local contact geometry

Add explicit interaction geometry rather than relying primarily on pooled state tokens:

- tool contact patch and local coordinates;
- object contact patch and local coordinates;
- table/fixture support patch;
- contact normal and tangent basis;
- local signed distances or compact local point/SDF samples;
- support edge and pivot axis;
- moment arm;
- fixture gap;
- table-edge margin and overhang;
- relative contact-point velocity;
- fixed friction parameters.

Because this phase uses one fixed tool, object, grasp, and fixture, first use exact scalar/local geometric features. Do not add a PointNet merely to encode constants. The purpose is to test whether the physically relevant local interaction variables reduce error. A later cross-category phase may replace these quantities with learned geometry encoders.

Ablate:

- `A4-global`: current scalar/global context;
- `A4-patches`: object/tool local patches;
- `A4-support`: patches plus table/fixture support geometry;
- `A4-full`: complete local interaction frame.

---

## 9. A5 — multimodal contact-outcome dynamics

Phase 4.1 showed that merely predicting a contact mode and feeding it to a shared continuous decoder was insufficient. Test models in which different physical modes have distinct continuous outcome distributions:

\[
p(x'\mid x,A)=\sum_m p(m\mid x,A)p(x'\mid x,A,m),
\]

with modes such as:

- no contact/no motion;
- sticking contact;
- sliding;
- positive/negative pivot;
- release and settle;
- object loss.

Ablate:

- `A5-mean`: ensemble MLP direct regression;
- `A5-shared`: mode classifier plus shared decoder, retained as the Phase 4.1-style control;
- `A5-mixture`: mode-specific mixture decoder;
- `A5-DiT`: x0-prediction DiT with sampled futures;
- `A5-DiT-mode`: DiT conditioned on explicit physical-mode tokens.

Use the same data, inputs, split, and evaluation protocol. Report parameter count and latency. Do not promote a model solely because its offline mean error is lower; it must also improve on-policy ranking or control.

---

## 10. A6 — uncertainty and risk calibration

Evaluate whether calibrated predictive uncertainty prevents the large-motion and object-loss failures seen in Phase 5.3.

Compare candidate costs based on:

- predictive mean only;
- mean plus epistemic uncertainty penalty;
- mean plus calibrated object-loss probability;
- CVaR over sampled/member outcomes;
- bounded displacement/risk guard followed by the goal cost.

Fit calibration only on development data. Report:

- loss Brier score and expected calibration error;
- uncertainty–error correlation;
- risk–coverage curves;
- task success, face change, and object loss;
- how often risk filtering removes the simulator-best candidate.

A risk method that reduces losses by refusing every useful pivot is not an improvement.

---

## 11. Ablation protocol

Avoid an uncontrolled full factorial sweep.

### 11.1 Individual-feature smoke

On a compact development set, compare each feature separately against `Base54`:

- `Base54`;
- `Base54+A1`;
- `Base54+A2`;
- `Base54+A3`;
- `Base54+A4`;
- `Base54+A5`;
- `Base54+A6`.

Use at least three training seeds for any variant close enough to be promoted. A single seed may eliminate a clearly failed implementation but cannot establish a small gain.

### 11.2 Cumulative construction

Promote only supported components, then build in this causal order:

1. on-policy matched data;
2. terminal macro dynamics;
3. executor-matched conditioning;
4. local contact geometry;
5. multimodal decoder;
6. calibrated risk.

Call the final promoted stack `Full54`. Run leave-one-component-out ablations on `Full54` for every promoted component.

### 11.3 Promotion bars

A component is retained only if it satisfies at least two of the following without materially degrading the third:

- at least 10% lower on-policy terminal rotation error on face-change transitions;
- at least 20% lower online candidate regret;
- at least +5 percentage points paired closed-loop task success;

and it must not increase object-loss rate by more than 2 percentage points. Treat smaller changes as inconclusive unless repeated seeds give a narrow paired interval.

The final learned controller is considered to have closed the fixed-pool oracle gap when its task success and face-change success are each within 5 percentage points of the one-step simulator selector on the same roots and candidate pool, with paired confidence intervals including parity.

---

## 12. Data-size ablation

Quantify both data amount and data composition. Construct nested, lineage-preserving subsets at:

- 0.125×;
- 0.25×;
- 0.5×;
- 1.0×;
- 2.0× only if the extra data adds unique state/action/mode coverage rather than duplicates.

Run the data-size curve for:

1. `Base54` on ordinary play;
2. `Base54` on matched-count DAgger data;
3. `Full54` on the promoted mixed dataset.

Use stratified subsets preserving the 50/50 flip-versus-planar composition and matched sibling groups. Train to the same registered convergence rule, report optimizer steps and wall-clock compute, and never split siblings or root lineages across train/validation/test.

For every data size report:

- unique root states;
- unique state cells and action signatures;
- primitive episodes and simulated ticks;
- stable face changes and matched failures;
- rot10/20/40 and terminal pose error;
- face-change and no-face errors separately;
- same-start and on-policy ranking metrics;
- downstream MPC success on the small paired panel;
- training and inference cost.

Plot prediction error and MPC success against both raw transition count and unique effective transition count. This separates useful diversity from repeated data volume.

---

## 13. Fixed three-task evaluation procedure

Freeze three paired simulation task suites.

### 13.1 Reorientation

- position is not scored except for workspace/loss safety;
- half of goals are yaw-only planar rotations;
- half require a 90-degree stable support-face change;
- report final rotation error, support-face accuracy, stable face-change rate, success, and loss.

### 13.2 Reposition

- target planar COM displacement is sampled within the verified reachable workspace;
- final orientation has a loose safety tolerance but is not the primary target;
- report final position error, success, unintended face-change rate, and loss.

### 13.3 Repose

- target includes both position and orientation;
- at least half of goals require a support-face change followed by yaw/position refinement;
- retain orientation-first staged planning as a shared controller rule: first solve support/orientation, then refine yaw and position, and return to orientation mode if it regresses;
- report joint success, rotation-only success, position-only success, face-change rate, final errors, and loss.

Default success thresholds, frozen before evaluation:

- orientation: geodesic error ≤15 degrees;
- position: planar COM error ≤3 cm;
- repose: both thresholds after settle and hold;
- no object loss.

Use adaptive but method-independent episode limits: shorter for reposition, longer for reorientation and repose. Register exact decision/tick budgets before seeing results.

Evaluation stages:

1. smoke: 12 paired roots per task;
2. development: 24 paired roots per task for every individual ablation;
3. confirmation: 96 paired roots per task for `Base54`, `Full54`, the strongest architecture control, random selection, and the simulator selector.

Thus each principal confirmation method has 288 episodes. Report per-task and aggregate values; never report only the aggregate.

---

## 14. Oracle diagnostics and candidate coverage

For every MPC decision on development roots, simulate all candidates from the same saved state and record:

- simulator-best candidate and settled outcome;
- whether any useful candidate exists;
- learned selected candidate;
- online regret;
- candidate family and stage;
- predicted and true loss;
- prediction error before and after execution.

Run:

- `Oracle-fixed`: one-step simulator ranking of the unchanged Phase 5.3 pool;
- `Oracle-full`: one-step simulator ranking of the pool with the repaired edge-flip contract and post-flip refinement;
- `Oracle-full-2step`: bounded two-macro simulator lookahead on a shortlisted development panel, as a diagnostic rather than a deployable baseline.

The existing simulator selector is greedy and is not a mathematical upper bound on long-horizon planning. Label it **privileged simulator selector**, not “perfect oracle.” Use it to separate ranking error from candidate/execution limitations.

If `Full54` matches `Oracle-fixed` but both remain far from success, prioritize candidate generation and execution. If `Oracle-full` improves but `Full54` does not, the remaining bottleneck is learned prediction/ranking for the newly admitted primitives.

---

## 15. Required metrics

### World-model prediction

- SO(3) geodesic error at ticks 10, 20, and 40;
- terminal settled orientation error;
- position error at the same horizons and terminal state;
- errors split by stable face change, no face change, primitive family, route, reached/constructed state, and on-policy/off-policy source;
- support-face accuracy and macro-F1;
- contact-mode macro-F1 and transition timing;
- loss Brier score, NLL/energy score where applicable;
- predictive spread and spread–error correlation.

### Candidate ranking

- Spearman correlation;
- top-1 regret;
- top-1 and top-3 recall;
- online regret on MPC-visited states;
- oracle-gap decomposition by primitive family and contact mode.

### Control

- reorientation, reposition, and repose success;
- aggregate success with exact denominator;
- stable face-change success;
- orientation-only and position-only success;
- final orientation and position errors;
- object loss;
- decisions/ticks to success;
- planner latency;
- route/primitive usage.

### Data

- state and action coverage;
- stable support-face transitions;
- actual flip-route share and actual stable-flip share;
- unique effective transitions per 1,000 charged ticks;
- duplicate state–action rate;
- root reachability and reset-source composition.

---

## 16. Required visualization and videos

Follow the repository embodied-AI figure conventions: lowercase `(a)/(b)` panels, exact sample counts, aggregation/variability in plot captions, and one main representation per dataset.

### 16.1 Fixture and task setup

Produce:

- top and oblique renders of the 10 mm × 10 mm rail with dimensions;
- a task gallery for reorientation, reposition, and repose;
- contact-patch and coordinate overlays for table, fixture, and edge pivots.

### 16.2 Complete accelerated play documentaries

For every principal collector, render all executed and admitted play episodes in chronological order—not a success-only highlight reel. Include:

- collector and seed;
- root and episode index;
- primitive family/stage;
- source type;
- contact mode;
- position/orientation change;
- support-face transition;
- success/failure/loss;
- duplicate/verification label.

Use deterministic acceleration high enough to keep each documentary manageable, but do not omit episodes. Store a JSON timeline mapping video time to episode IDs. Produce a separate concise highlight reel only as an additional artifact.

### 16.3 World-model prediction video

Create a side-by-side simulator video containing, for identical states and actions:

- ground-truth rollout;
- Base54 prediction;
- A1 DAgger prediction;
- Full54 prediction;
- sampled futures or ensemble members;
- terminal settled prediction.

Overlay true and predicted object frames/ghost meshes, rotation and position error, support/contact mode, uncertainty, and object-loss probability. Include ordinary pushing, yaw, table pivot, fixture pivot, table-edge flip, successful mode transitions, and matched failures. Include at least 10 examples per physical mode and publish the deterministic selection manifest.

### 16.4 Same-scene MPC comparison

For identical roots and goals, create synchronized rollout mosaics comparing:

- random selection;
- Base54;
- Base54+A1;
- Full54;
- privileged simulator selector.

Produce separate mosaics for reorientation, reposition, and repose. Annotate candidate selected, predicted/realized cost, route, current goal error, support face, loss risk, and success. Include both successes and representative failures selected by registered rules.

### 16.5 Quantitative visualizations

Produce:

- data-size scaling curves for offline error, on-policy error, ranking regret, and MPC success;
- base-play versus DAgger state-coverage embeddings with on-policy MPC states highlighted;
- predicted-versus-realized candidate-cost plots;
- uncertainty calibration and risk–coverage plots;
- confusion matrices for support face and contact mode;
- ablation plot or table showing the paired effect of A1–A6;
- oracle-gap waterfall: candidate unavailable, prediction/ranking error, execution failure, post-flip refinement failure.

Every quantitative caption must state statistic, variability, and sample size.

Copy final evidence with a README and source-path manifest to `interesting_results/54/`. Keep full-resolution originals under `results/phase_5_4/`.

---

## 17. Safe disk-space cleanup before large collection

Current free space at planning time is approximately 59 GB. Earlier phases contain many raw play shards, simulator snapshots, optimizer states, and superseded checkpoints. The user authorizes deletion of low-risk raw data and old checkpoints from Phase 4 and earlier, but historical evidence and live dependencies must remain intact.

### 17.1 Never delete

- anything under `docs/`;
- anything under `interesting_results/`;
- source code, scripts, assets, job specifications, or environment files;
- Markdown/JSON/CSV result tables, registries, split files, manifests, run logs, plots, and final videos;
- Phase 5, 5.1, 5.2, 5.3, or 5.4 artifacts;
- `results/phase_3_8/models/l1_38b/ensemble.pt` and every config/statistics file needed to load it;
- `results/phase_3_11/models/l1_G2_s0/` if still referenced by a current gate;
- `results/phase_4_1/models/.pause`, because current training scripts reference it;
- any file referenced by current scripts, manifests, symlinks, reports, or checkpoint metadata.

### 17.2 Candidate low-risk classes

Only after dependency auditing, consider individual files in Phase 4 and earlier from these classes:

- raw play trajectory shards and saved simulator snapshots whose aggregate metrics and final videos already exist;
- optimizer states for closed models;
- `last`, periodic, smoke, and superseded checkpoints when a verified `best`/promoted checkpoint remains;
- scratch evaluation caches and temporary decoded frames;
- duplicate rendered videos only when a byte-identical or higher-quality copy exists in a preserved path;
- rebuildable large cache files not used by the current code.

Do not delete an entire phase directory or use an unresolved recursive glob.

### 17.3 Required cleanup procedure

Implement `scripts/v54/prune54.py` with dry-run as the default. It must:

1. inventory Phase 4-and-earlier files with path, size, type, modification time, and SHA-256 for every proposed deletion;
2. scan `docs/`, `scripts/`, `src/`, `jobs/`, `AGENTS.md`, and `CLAUDE.md` for path references;
3. resolve symlinks and reject anything outside the allowlisted old-result roots;
4. emit `results/phase_5_4/storage/prune_candidates.tsv` and a human-readable summary by phase and file class;
5. emit an exact immutable deletion manifest before applying it;
6. delete only the explicit files in that manifest—never directories or wildcard expansions;
7. record deleted byte count, completion status, and any failed path;
8. leave a provenance README explaining which historical experiments can no longer be fully replayed;
9. run load/smoke checks for every retained historical model used in Phase 5.4;
10. record `df -h` and per-phase `du` before and after.

Before apply mode, verify there are no running jobs writing any candidate path. Because deletion is intended to free disk, moving files to a trash directory on the same filesystem does not count as cleanup. The manifest is the recovery record; deleted raw data may not be recoverable.

Target at least 80 GB free before the large Phase 5.4 confirmation runs if the safe candidate set permits it. If the dependency-safe cleanup cannot reach that target, keep the evidence and reduce new raw snapshot retention rather than deleting protected artifacts.

For new Phase 5.4 data, store one canonical trajectory representation, compress video only after the raw metrics are sealed, and delete temporary frames after video integrity checks.

---

## 18. Execution stages and stop/go gates

### Gate 0 — integrity, cleanup, layout

- audit repository state without reverting user changes;
- generate and apply only the safe cleanup manifest;
- register the rail and fixed physics;
- verify tool/object/fixture/table collision geometry;
- pass reachability, contact, snapshot restore, and resume tests.

### Gate 1 — primitive and data smoke

- verify table, fixture, and edge pivot routes;
- verify yaw and translation in both relevant directions;
- confirm the 50/50 group accounting;
- confirm stable-face-change labels require measured contact and settled endpoints;
- confirm duplicate rejection and charged-tick accounting.

If a route has near-zero yield, repair the primitive/executor before collecting a large dataset. Do not compensate by duplicating its rare successes.

### Gate 2 — Base54 reproduction

- train the current ensemble recipe;
- reproduce offline and small closed-loop metrics on the new rail;
- measure the new privileged simulator-selector ceiling;
- freeze splits, roots, candidate seeds, and gates.

### Gate 3 — A1 on-policy aggregation

- complete three aggregation rounds;
- compare selected-only, random-branch, matched-branch, matched-count, and full-count variants;
- proceed only if on-policy prediction or ranking improves without more losses.

### Gate 4 — A2–A6 individual ablations

- run compact individual-feature screens;
- promote only features meeting the registered bars;
- save negative results with mechanistic diagnostics.

### Gate 5 — Full54 and architecture control

- construct the cumulative promoted stack;
- run leave-one-out ablations;
- compare matched Ensemble MLP and x0-DiT versions;
- select on development evidence only.

### Gate 6 — data-size study

- train nested-size variants;
- measure offline, on-policy, and small-panel control scaling;
- identify whether remaining error is data-limited or representation-limited.

### Gate 7 — sealed three-task confirmation

- run 96 paired roots per task for principal methods;
- compute per-task and aggregate statistics;
- compare learned selectors to both fixed-pool and full-pool privileged simulator selectors.

### Gate 8 — evidence and closeout

- render and verify all required videos/figures;
- update `RUN_LOG_54.md`, `RESULTS_54.md`, `REPORT_54.md`, and `HANDOFF_54.md`;
- include exact denominators, deltas against named baselines, uncertainty, failures, and interpretation;
- copy curated artifacts to `interesting_results/54/` with provenance;
- record remaining disk/RAM/VRAM and all unfinished resumable jobs.

Do not claim success from offline error alone. The phase succeeds only if the same intervention improves on-policy prediction/ranking and produces a paired downstream gain, or if it cleanly falsifies a proposed bottleneck.

---

## 19. Resource and provenance requirements

- Monitor disk, RAM, VRAM, GPU temperature, and running user applications.
- Never terminate Chrome or unrelated user processes.
- Use one GPU training job at a time unless memory and thermal measurements justify otherwise.
- Use atomic writes for registries, manifests, and result tables.
- Resume completed roots/episodes rather than rerunning them.
- Store code/config/data hashes with every model and evaluation.
- Keep development, ablation, and sealed confirmation roots disjoint.
- Label every privileged input or simulator query explicitly.
- Never backfill missing results with estimates.

The final report must answer, with evidence:

1. Did DAgger-style matched on-policy augmentation reduce the play-to-MPC distribution gap?
2. Which of A1–A6 reduced physical prediction error, which improved ranking, and which improved task success?
3. Did any learned controller reach statistical parity with the privileged simulator selector on the same candidate pool?
4. How did data size affect offline prediction, on-policy prediction, and downstream MPC success?
5. What fraction of the remaining gap comes from candidate coverage, prediction/ranking, execution, and post-flip refinement?

