# Phase 4.1 — Minimum Validation of a Mode-First, Contact-Local DiT World Model

Status: execution plan, written before Phase 4.1 experiments. Phase 3.12 is
closed and immutable. This phase is a small, diagnosis-driven intervention: it
tests whether a mode-first target, local contact geometry, a fixed dense contact
horizon, and matched counterfactual data repair the prediction and ranking
failures of the Phase 3.12 DiT. It does **not** train or evaluate action
generation.

New Phase 4.1 code, records, and artifacts belong in:

- `docs/cross_effector_wm_4_1/`
- `scripts/v41/`
- `src/opportunistic_play/phase41/`
- `results/phase_4_1/`
- `interesting_results/401/`

Do not modify closed Phase 3.12 records. Reuse code through imports or frozen
copies with provenance rather than editing old result-generating paths.

## 1. Research question and success criterion

Can an action-conditioned DiT world model predict discontinuous contact-rich
outcomes well enough to improve same-start action ranking and closed-loop MPC
when it:

1. predicts contact-mode transitions before continuous physical state;
2. retains local tool--object--support geometry;
3. models a fixed, densely sampled 40-tick contact segment; and
4. trains on matched counterfactual branches around pivot/slip/loss boundaries?

The phase is successful only if the updated world model improves both an
offline decision metric and measured MPC performance. Lower denoising loss or
better best-of-many samples alone is insufficient.

### Historical reference that must remain visible

On the Phase 3.12 Gate-B set, the Phase 3.12 DiT underperformed the historical
ensemble on mean prediction and same-start ranking:

- support-change rotation error: 65.3 deg vs 48.8 deg on Phase 3.8 data and
  76.7 deg vs 62.7 deg on Phase 3.11 data;
- ranking Spearman rho: 0.23 vs 0.36 and 0.29 vs 0.31;
- ranking regret: 18.4 deg vs 12.8 deg and 21.2 deg vs 17.0 deg;
- quarter-panel MPC: 63/104 valid successes (60.6%) vs 70/104 (67.3%) for
  Anchor-MPC.

The Phase 3.12 DiT had better closest-of-eight and likelihood, but its samples
were too diffuse to rank actions reliably. Phase 4.1 must therefore optimize
mode accuracy, calibrated physical prediction, and same-start ranking rather
than sample diversity alone.

## 2. Frozen scope: a one-fifth development benchmark

### 2.1 Freeze the panel before training

Construct `SMOKE41` from the 480-scene benchmark using a deterministic manifest
rule before inspecting any Phase 4.1 result:

- 96 scenes (one fifth of 480);
- approximately one fifth of unique tool categories and one fifth of unique
  target-object categories in the full benchmark;
- preserve ID, unseen-instance, unseen-category, task-family, fixture/no-fixture,
  support-change/non-support-change, and easy/hard strata as far as the reduced
  panel permits;
- include table pivot, low-fixture pivot, table-edge interaction, ordinary
  reposition, yaw, and no-motion/contact-failure cases;
- include all selected scenes even when an arm fails or becomes invalid.

Write the immutable scene IDs and a coverage audit to:

- `docs/cross_effector_wm_4_1/SMOKE41_ids.txt`
- `results/phase_4_1/manifests/smoke41.json`
- `results/phase_4_1/analysis/smoke41_coverage.json`

Do not assume that one fifth of categories yields exactly one fifth of scenes.
Select categories first by a hash-stratified rule, then choose 96 scenes within
that category subset. Record the actual counts rather than inventing them.

### 2.2 Development data

Use only data whose tool and target categories are admitted by `SMOKE41` for
the primary comparison. Build a small root-lineage-disjoint train/validation/
test split. Keep the test roots untouched until a model configuration is
frozen.

The first pass should use no more than approximately one fifth of the compatible
Phase 3.12 training volume and a smaller fixed validation set. Recommended
initial budgets are:

- screening validation: 256 fixed chunks;
- promotion validation: 1,024 fixed chunks, including every available matched
  sibling in the selected test roots up to the declared cap;
- screening training: 4k--6k optimizer steps per ablation;
- promoted training: 15k steps, extended to at most 30k only while the frozen
  validation metrics still improve.

These are compute-control values, not scientific claims. Report actual chunks,
ticks, roots, episodes, tool/object/grasp/fixture contexts, and mode transitions.

## 3. Prediction problem

The model predicts physical futures conditioned on measured history, geometry,
rigid grasp, fixture/table geometry, and an externally supplied action segment:

\[
p(z_{1:H}, s_{1:H}\mid h_t, g, A_{t:t+H-1}), \qquad H=40,
\]

where `A` is the recorded or MPC-proposed action sequence, `z` is a physical
contact-mode sequence, and `s` contains object pose, twist, contact quantities,
support face, and termination state. The goal is excluded from the physical
prediction model. There is no action mask and no action-generation objective.

### 3.1 Factorized contact mode

The requested labels are not mutually exclusive: a target may simultaneously
contact the tool, rest on the table, and pivot. Do not collapse them into one
nine-way softmax. Represent each tick as:

\[
z_t=(r_t,k_t,e_t),
\]

with:

- contact/support relation `r_t`: multi-label flags for free, tool--object
  contact, table support, and fixture support;
- local kinematic regime `k_t`: none, stick, slide, or pivot;
- event/termination `e_t`: ongoing, release, or object loss.

This factorization retains all requested semantics:

`free`, `tool contact`, `table support`, `fixture support`, `stick`, `slide`,
`pivot`, `release`, and `loss`.

Derive labels from measured contact pairs, impulses/force proxies, relative
tangential motion, angular motion around a support/contact axis, support-face
change, and workspace/object-loss events. Audit at least 100 labelled sequences
visually. Store both the factorized labels and a human-readable combined state.

### 3.2 Mode-first prediction

Implement two explicit stages:

1. a discrete mode decoder predicts `p(z_1:H | h, g, A)`;
2. a continuous diffusion decoder predicts
   `p(s_1:H | z_1:H, h, g, A)`.

During early training, condition the continuous decoder on ground-truth modes.
Then mix ground-truth and sampled/predicted modes using a recorded schedule so
that deployment does not suffer an unmeasured teacher-forcing gap. Evaluate
three diagnostic conditions:

- oracle modes supplied to the continuous decoder;
- modes predicted by the model;
- no mode conditioning.

The oracle-mode condition is diagnostic, not a deployable baseline. If oracle
modes help but predicted modes do not, improve the mode model or its data rather
than enlarging the continuous decoder.

### 3.3 Local contact geometry

Retain pooled global geometry for context, but add proposal-specific local
tokens computed only from current geometry and the supplied action:

- anticipated exposed tool patch and local tool point set;
- corresponding target-object patch;
- current table or fixture support patch;
- local positions, normals, tangent basis, curvature/edge descriptors;
- signed distance or closest-point distance along the nominal tool trajectory;
- relative approach direction, speed, and intended normal/tangential motion;
- rigid tool-to-gripper grasp transform and exposed affordance patch ID.

Express local geometry in object-centric and patch-centric frames while keeping
gravity explicit. Local tokens must not use future measured contact locations;
that would leak the outcome. Add an audit that recomputes every token from only
the pre-contact state and action.

### 3.4 Fixed dense contact horizon

Extract a fixed 40-low-level-tick segment aligned to the first meaningful
tool--object or object--fixture/table contact. Retain the full 40-tick action and
contact streams. If memory prevents one token per tick, use a pre-registered
stride-2 representation with event ticks inserted explicitly; do not revert to
eight anchors spanning variable-duration primitives.

Record pre-contact context separately. Do not allow variable navigation time to
consume the prediction horizon. Each sample should represent contact acquisition
or the final short approach, interaction, possible release, and early settling.

## 4. Matched counterfactual data

Ordinary play should not be expanded indiscriminately. Generate data from a
small set of verified pre-contact roots in the selected category subset.

For each root, execute 8--16 sibling branches that perturb a structured set of
parameters around the same physical state:

- contact point by a few millimetres in local tangent directions;
- approach direction and arc direction;
- tangential speed and normal loading proxy;
- fixture distance/height within the benchmark limits;
- table-edge overhang where applicable;
- release timing;
- small action-amplitude and timing perturbations.

Collect complete matched outcomes: no contact, contact without rotation, stick,
slide, pivot, release/settle, support-face change, and loss. Use a reliable
primitive/oracle only to seed complete successful routes. Graph reset then
branches around contact establishment, maintained pivot, near-tipping, and
release milestones. Keep ordinary and on-policy transitions so the dataset does
not become a collection of artificially staged edge cases.

Recommended initial mixture for Phase 4.1:

- 50% matched counterfactual siblings;
- 25% verified complete pivot/support-change trajectories;
- 15% MPC on-policy failures/recoveries;
- 10% ordinary motion and no-contact negatives.

Treat these as initial collection targets. Report achieved counts by the joint
coverage cell

`primitive x support relation x kinematic mode x initial face x local patch x outcome`,

not just global class frequency. Never duplicate a trajectory to claim added
coverage.

## 5. Model and training controls

Start from the Phase 3.12 compact DiT scale. Preserve a matched parameter-budget
comparison wherever architecture changes. Use future-only training in every
primary Phase 4.1 model:

- no action-generation mask;
- no configuration-completion mask;
- no goal token in dynamics prediction;
- EMA and checkpointed optimizer/RNG state;
- root-lineage-disjoint splits;
- class-aware sampling over transition cells, with sample weights recorded;
- rotation represented and decoded on SO(3), with validity checks;
- forces normalized by declared units and clipped only using train statistics.

Losses should include:

- multi-label relation loss;
- categorical kinematic/event loss;
- transition-boundary timing loss;
- continuous diffusion/state loss conditioned on mode;
- geodesic rotation loss or a rotation-aware auxiliary loss;
- support-face and physical-validity auxiliaries;
- force/contact consistency loss where the simulator signal is reliable.

Do not let abundant table-support ticks dominate the sequence objective. Report
loss and recall per factor and transition, not only a weighted total.

## 6. Twelve controlled ablations

Run a successive-halving screen rather than twelve full trainings. Every variant
uses the same training examples, split, optimization-step budget, seeds, and
evaluation code unless the row explicitly changes data.

| ID | Variant | Question isolated |
|---|---|---|
| A0 | compact Phase 3.12-style DiT, future-only | reduced-panel reference |
| A1 | A0 + fixed 40-tick dense horizon | did variable sparse anchoring hide transitions? |
| A2 | A1 + flat nine-label auxiliary head | does any mode supervision help? |
| A3 | A1 + factorized mode auxiliary heads | is non-exclusive mode representation necessary? |
| A4 | A3 + mode-first continuous decoder, teacher-forced modes | maximum value of correct modes |
| A5 | A4 + predicted-mode conditioning | deployable mode-first model |
| A6 | A5 + scheduled oracle/predicted-mode mixing | does exposure control close the teacher-forcing gap? |
| A7 | A6 + local contact-patch tokens | value of proposal-specific local geometry |
| A8 | A7 without pooled geometry | are local tokens sufficient or complementary? |
| A9 | A7 + transition-cell-balanced sampler | value of balanced optimization on fixed data |
| A10 | A9 + matched counterfactual data | value of paired physical boundaries |
| A11 | A10 + physics-consistency/support-face auxiliaries | value of structured continuous supervision |

Also evaluate, without counting them as trainable DiT ablations:

- the historical Phase 3.12 ensemble on the same held-out chunks;
- a retrained, matched-input ensemble with the same local geometry and 40-tick
  target where practical;
- no-motion prediction;
- simulator rollout as a training-free upper-bound diagnostic.

`Anchor-MPC` denotes the frozen controller of record using the historical
ensemble; it is not a separate world-model arm from that ensemble.

Screen all A0--A11 at 4k--6k steps on the fixed 256-chunk validation set. Promote
the best four by a pre-registered composite of support-change rotation, mode
transition F1, and same-start ranking regret. Train those four to 15k steps on
the 1,024-chunk validation set. Promote at most two to 30k only if they continue
to improve. Report all variants, including failed ones.

## 7. Metrics

### 7.1 Coverage and data quality

- number of episodes, 40-tick segments, roots, and sibling groups;
- transitions per tool--object--grasp--fixture context;
- count and entropy of factorized modes and mode transitions;
- complete pivot and settled support-change counts;
- matched outcome diversity per root;
- local contact-patch coverage and category/geometry coverage;
- fraction from scripted primitive, graph reset, ordinary play, and MPC on-policy
  collection.

### 7.2 Physical prediction

- SO(3) geodesic error at 10, 20, and 40 ticks (mean, median, and calibrated
  quantiles);
- object COM error and twist error;
- support-change and non-support-change errors separately;
- landing-face top-1 and top-k recall;
- relation macro-F1, kinematic-mode macro-F1, event macro-F1;
- transition-boundary timing error and sequence edit distance;
- force/contact error and calibration where labels are trustworthy;
- NLL/calibration, physical-invalidity rate, sample spread, latency, RAM/VRAM;
- mean prediction and closest-of-k, clearly separating deployable from oracle
  sample selection.

### 7.3 Decision metrics

On held-out same-root siblings:

- Spearman rank correlation between predicted and realized final goal error;
- top-1 regret and top-3/top-5 recall of simulator-successful actions;
- support-change action recall;
- risk calibration and expected calibration error;
- ranking latency under the fixed MPC candidate budget.

### 7.4 Closed-loop metrics

- settled task success with valid denominator and Wilson interval;
- face/support-change success;
- object loss, contact timeout, no-progress timeout;
- candidate decisions and replans per episode;
- planning and rollout latency;
- paired discordances against Anchor-MPC and exact McNemar test when sample size
  supports it.

## 8. Gates and adaptive loop

### Gate A — labels, leakage, and implementation

Pass only if:

- manual audits confirm factorized mode labels and transition timing;
- local tokens are reproducible from pre-contact state/action only;
- all rotations and contact states decode physically;
- train/validation/test lineages and benchmark scenes are disjoint;
- no NaN, uncontrolled OOM, or silent missing-token fallback occurs.

### Gate B — small offline screening

A variant is promising if, relative to A0 on the same 256 chunks, it improves
at least two of the following without a greater than 10% regression in the
third:

- support-change rotation error by at least 10%;
- mode-transition macro-F1 by at least 0.05 absolute;
- same-start ranking regret by at least 10% or rho by at least 0.05.

Use this only to promote variants, not as a paper claim.

### Gate C — held-out offline comparison

The frozen winner must beat the historical ensemble on at least one decisive
metric and remain non-inferior on the other:

- at least 10% lower support-change rotation error; or
- at least +0.05 ranking rho / 10% lower ranking regret;

with no more than 10% degradation on non-support-change prediction and no
material increase in physical-invalidity rate. Predicted-mode performance, not
oracle-mode performance, determines promotion.

### Gate D — closed-loop micro-smoke

Run the best four offline variants and Anchor-MPC on a frozen 24-scene subset of
`SMOKE41`. Add the matched-input ensemble only if it passes Gate C. Only the
world model may change; keep candidate generation, feasibility filters, cost,
execution, and replanning fixed. Promote at most two updated models.

### Gate E — paired 96-scene smoke

Run Anchor-MPC and the promoted Phase 4.1 model(s) on all 96 scenes. A model
counts as improved only if it produces at least +5 net paired successes over
the Anchor reference, does not increase object loss by more than one episode,
and improves support-change success. Report uncertainty; do not claim
significance if the panel is too small.

### Adaptive diagnosis if the model does not improve

Do not repeat the same training recipe. Use this decision table:

| Observation | Interpretation | Next intervention |
|---|---|---|
| oracle mode helps, predicted mode fails | mode recognition/data problem | refine labels; add matched mode boundaries; retrain mode decoder |
| local patches help mode but not pose | continuous decoder/coordinate problem | inspect patch frames, SO(3) target, force normalization |
| best-of-k good, sample mean/ranking bad | selection/calibration problem | mode-marginal scoring, likelihood-weighted or risk-calibrated ranking |
| all DiTs lose to matched-input ensemble | architecture/data regime mismatch | reduce DiT capacity or use ensemble as primary WM; do not scale blindly |
| simulator ranking also fails in MPC | proposal/executor bottleneck | stop WM retraining; repair candidate coverage/contact execution |
| training and validation both poor | underfitting or missing inputs | inspect capacity and observation sufficiency |
| training good, held-out poor | category/patch overfitting | add geometric diversity and stronger lineage/category split |

After each intervention, rerun only the minimum relevant ablations and retain a
complete audit trail. At most two adaptive retraining cycles should occur before
closing Phase 4.1 with a negative result and a supported diagnosis.

## 9. Qualitative evidence

Produce compact, provenance-linked evidence for the promoted model:

1. same-root matched branches showing pivot, slide, no-motion, and loss;
2. predicted mode sequence above measured mode sequence;
3. predicted pose/contact rollout beside the simulator rollout at 1.0x time;
4. historical ensemble vs updated DiT on the same actions;
5. Anchor-MPC vs updated-WM MPC on the same initial scene.

Every video must follow the repository video standard in `CLAUDE.md`, including
measured goal/state sidebars, contact annotations where required, original
simulation speed, readable native resolution, and immutable episode provenance.

## 10. Operational discipline

- Record every command, configuration, git hash, dataset hash, and decision in
  `docs/cross_effector_wm_4_1/RUN_LOG_41.md`.
- Maintain `RESULTS_41.md`, `REPORT_41.md`, and `HANDOFF_41.md`; distinguish
  measured results from hypotheses and planned work.
- Use bounded, checkpointed jobs. Save model, optimizer, EMA, RNG, sampler, and
  split state atomically.
- Monitor RAM, VRAM, GPU temperature, and free disk. Do not terminate unrelated
  applications or remove prior artifacts.
- Load one large dataset process at a time. Prefer memory-mapped/indexed chunks
  and avoid the Phase 3.12 multi-loader OOM pattern.
- Stop an ablation early only by the pre-registered screening rule; preserve its
  checkpoint and metrics.
- Do not tune on `SMOKE41` closed-loop outcomes before the final 96-scene run.

## 11. Required deliverables

- frozen category and 96-scene manifests with coverage audit;
- mode-labelling definition and 100-sequence visual audit;
- matched-counterfactual collection report;
- A0--A11 ablation table with actual sample sizes and compute;
- offline prediction, mode, calibration, and ranking tables;
- paired 24-scene and 96-scene MPC results;
- learning curves and prediction/ranking plots with sample size and variability;
- qualitative videos and video QA report;
- complete run log, result report, failure diagnosis, and handoff;
- a clear final verdict: improved, not improved, or inconclusive, with the
  evidence and next causal intervention.

## 12. Stop conditions

Stop expensive work and document the reason if:

- the data or label audit fails;
- local geometry contains outcome leakage;
- the historical baseline cannot be reproduced on the reduced panel;
- simulator-ranked candidates reveal that proposal/execution, rather than WM
  prediction, is the dominant ceiling;
- two adaptive model/data cycles fail to improve held-out ranking;
- resource limits threaten unrelated user processes or artifact integrity.

Negative evidence is a valid result. Do not expand to the 480-scene benchmark
or add action generation in Phase 4.1 unless the stated prediction, ranking, and
MPC gates are met.
