# Phase 4.2 — Scaling Laws for Data Volume, Interaction Diversity, and World-Model Class

Status: execution plan, to begin after Phase 4.1 has produced a validated data
schema and frozen world-model implementations. Phase 4.2 measures how data
amount and physical diversity affect offline dynamics prediction and downstream
MPC. It does **not** train an action generator.

New Phase 4.2 code, records, and artifacts belong in:

- `docs/cross_effector_wm_4_2/`
- `scripts/v42/`
- `src/opportunistic_play/phase42/`
- `results/phase_4_2/`
- `interesting_results/402/`

All Phase 4.1 and earlier records remain immutable.

## 1. Questions

Phase 4.2 answers four questions:

1. How much matched contact-rich data is required before prediction and action
   ranking improve?
2. At a fixed number of transitions, does diversity across tools, objects,
   grasps, and fixtures improve compositional and category generalization?
3. Does the updated DiT use additional volume/diversity more effectively than
   an ensemble world model?
4. When prediction improves, does the gain survive candidate ranking and
   closed-loop MPC, and how far is it from simulator rollout as an upper bound?

The study must separate **data volume** from **data diversity**. Increasing the
number of categories while also increasing total transitions is not a valid
diversity ablation.

## 2. Preconditions inherited from Phase 4.1

Freeze before Phase 4.2:

- the 40-tick dense contact segment and normalization;
- factorized contact-mode labels;
- local patch tokenization and no-leakage audit;
- matched-counterfactual root/sibling definition;
- the strongest validated Phase 4.1 DiT configuration;
- a matched-input ensemble architecture and parameter accounting;
- the frozen MPC proposal generator, feasibility filters, cost, executor, and
  replanning loop;
- all evaluation metrics and ID/OOD split rules.

If Phase 4.1 does not produce a DiT that passes its offline ranking gate, Phase
4.2 may still run as a data-scaling diagnosis, but it must not launch the full
closed-loop matrix. First adapt the failed component using Phase 4.1's causal
diagnosis, then freeze the revised architecture.

## 3. Canonical unit and terminology

A **configuration** is one fixed
`tool x target object x rigid grasp x fixture/layout` context. Different initial
support faces and root states belong to that configuration but are counted
separately in the coverage audit.

A **primitive episode** is one executed contact interaction from the declared
pre-contact/root state through interaction and early settling. A **transition
segment** is the fixed 40-tick training window extracted from that episode.

A **matched sibling group** contains multiple primitive episodes restored from
the same root and perturbed in contact/action parameters. Never count low-level
ticks as independent episodes.

## 4. Dimension 0: data amount

Define `X1` exactly, rather than as an approximate aspiration:

- 1,500 primitive episodes per selected configuration;
- at least 300 pivot/support-change attempts, including successful and failed
  transitions;
- 75 matched sibling roots, each with 8--16 branches where feasible;
- all other episodes cover ordinary contact, no-contact negatives, recovery,
  release, slide, loss, and MPC on-policy states.

If physics or reachability makes a quota impossible for a configuration, report
the achieved count and do not fill the gap with duplicate episodes.

Nested volume subsets are selected by root hash so every smaller subset is a
strict subset of the next:

| Level | Fraction of X1 | Episodes/config | Support-change attempts/config | Matched roots/config |
|---|---:|---:|---:|---:|
| X0.03 | 0.03 | 45 | 9 | 3 |
| X0.1 | 0.10 | 150 | 30 | 8 |
| X0.3 | 0.30 | 450 | 90 | 23 |
| X0.6 | 0.60 | 900 | 180 | 45 |
| X1 | 1.00 | 1,500 | 300 | 75 |

Use stratified nested sampling so the smaller subsets retain mode/outcome
variety. Report both nominal and achieved counts. Because the smallest rows are
statistically noisy, use at least three training seeds for promoted scaling
curves.

## 5. Dimension 1: physical diversity

Correct the duplicate user label to four levels:

- `C1`: 1 tool, 1 object, 1 grasp, 1 fixture/layout;
- `C3`: 3 tools, 3 objects, 3 grasps per admitted tool where available, and
  3 fixture/layout conditions;
- `C5`: 5 tools, 5 objects, 5 grasps per admitted tool where available, and
  5 fixture/layout conditions;
- `C10`: 10 tools, 10 objects, up to 10 diverse stable grasps per admitted
  tool, and 10 fixture/layout conditions.

Here fixture/layout includes absence, low fixture type, pose, and height; it
does not claim ten semantically distinct fixture object categories.

Do **not** enumerate the full Cartesian product. `C10` would otherwise imply up
to 10,000 contexts and confound diversity with a massive volume increase. Build
a deterministic balanced covering design:

- each admitted tool, object, grasp, and fixture condition appears equally often
  within tolerance;
- every tool and object is paired with multiple partners;
- each grasp is used only with its valid parent tool;
- fixture absence and table-only interaction remain represented;
- local geometry/affordance diversity is maximized using a frozen geometric
  clustering rule;
- selected combinations and omitted combinations are recorded before training.

Create two diversity studies:

### 5.1 Volume-controlled diversity

Hold the **total** number of primitive episodes fixed while increasing C1 to
C10. This isolates whether broader physical coverage helps generalization when
each configuration receives fewer examples.

Use a common total budget determined after the Phase 4.1 throughput audit. The
default is the achieved total of the `X0.3-C5` cell. Distribute that total evenly
over the covering design and preserve the matched/support-change fractions.

### 5.2 Per-configuration-controlled diversity

Hold episodes per configuration fixed at selected X levels and increase the
number of covered configurations. This measures the benefit of additional data
and diversity together and must be labelled as such. Run this only on promoted
cells because it is substantially more expensive.

## 6. Dimension 2: world-model class

### D — Mode-first local-geometry DiT

Use the frozen Phase 4.1 winner. It predicts mode sequence first and continuous
physical state second, conditioned on the supplied 40-tick action sequence.

### E — Ensemble world model

Train a matched-input ensemble on identical subsets and splits. It should
receive the same measured history, global and local geometry, action sequence,
and mode labels. Match parameter count or disclose the difference. Report both:

- the matched-input ensemble, which isolates architecture;
- the frozen historical ensemble, which anchors progress against prior phases.

Do not call architecture better merely because it receives stronger inputs or
more data.

### S — Simulator rollout as world model

Restore the exact simulator state and execute the candidate action segment. This
is a training-free upper-bound diagnostic for prediction/ranking under the same
physics, not a deployable learned method and not a fair real-world baseline.
Report restore failures, stochasticity, wall-clock latency, and any mismatch
between logged and replayed dynamics. Simulator prediction error is meaningful
only after replay integrity passes.

## 7. Efficient experimental design

A naive `5 volumes x 4 diversities x 2 learned models x 3 seeds` study requires
120 trainings before diagnostics. Use a staged fractional design with clear
promotion rules.

### Stage A — volume scaling

At medium diversity `C5`, train D and E on X0.03, X0.1, X0.3, X0.6, and X1.
Use three seeds. This estimates the data-volume curve.

### Stage B — diversity scaling

At fixed total volume equal to the `X0.3-C5` budget, train D and E on C1, C3,
C5, and C10. Use three seeds. This estimates the volume-controlled diversity
curve.

### Stage C — interaction/corner cells

Train the four corner cells and one centre cell:

- X0.03-C1;
- X0.03-C10;
- X1-C1;
- X1-C10;
- X0.3-C5.

Use one seed for screening and promote surprising or decision-relevant cells to
three seeds. These cells test whether model class changes the interaction
between data amount and diversity.

### Stage D — simulator upper bound

Evaluate simulator ranking once on every frozen evaluation root/action pool. It
has no training-data cell. Repeating it under every X/C label would be
misleading duplication.

### Stage E — closed-loop promotion

Run MPC only for:

- the best DiT cell by held-out ranking;
- the best matched-input ensemble cell;
- Anchor-MPC, the frozen controller of record using the historical ensemble;
- simulator-ranked MPC as an upper-bound diagnostic;
- at most two lower-data cells needed to establish sample efficiency.

Do not run closed-loop MPC for every weak screening model.

## 8. Splits and evaluation panels

All splits are root-lineage-disjoint. In addition, define:

- **ID-context:** seen tool, object, grasp family, fixture condition, and seen
  combinations; new roots/actions;
- **unseen combination:** seen individual factors but unseen tool--object--grasp--fixture
  combinations;
- **unseen instance:** new geometry instance within admitted categories;
- **unseen category:** held-out tool and/or target category;
- **contact-boundary:** held-out matched roots near pivot/slide/loss boundaries;
- **support-change:** tasks requiring a landing/support-face change;
- **ordinary motion:** reposition/yaw/contact without support change.

Freeze the offline test roots and closed-loop scene IDs before training. Use the
Phase 4.1 96-scene panel for initial closed-loop promotion. Expand to the full
480-scene benchmark only if a learned model passes the Phase 4.1-style prediction
and MPC gates.

## 9. Metrics

### 9.1 Data coverage

- primitive episodes, transition segments, unique roots, sibling groups;
- unique tools, objects, grasps, fixture conditions, and configurations;
- transition-cell coverage and entropy;
- support-change attempt/success counts;
- number of distinct outcomes per matched root;
- local contact-patch cluster coverage;
- graph-reset, primitive-guided, ordinary-play, and MPC-on-policy proportions.

### 9.2 Prediction

- SO(3) geodesic error at 10/20/40 ticks, overall and by support-change status;
- COM/twist error;
- relation, kinematic-mode, and event macro-F1;
- transition-boundary timing error and sequence edit distance;
- landing-face top-1/top-k accuracy;
- force/contact error and calibration;
- NLL, expected calibration error, physical-invalidity rate, sample spread;
- inference latency, peak RAM/VRAM, and parameters.

### 9.3 Same-start decision quality

- Spearman rho and Kendall tau;
- top-1 goal-error regret;
- top-3/top-5 recall of simulator-successful actions;
- desired-mode/support-change recall;
- risk calibration and failure/loss recall;
- planner latency at the same candidate and sample budget.

### 9.4 Closed-loop MPC

- valid settled task success with Wilson 95% interval;
- support-change success and landing-face correctness;
- object loss, contact timeout, no-progress timeout;
- decisions/replans and simulated time to success;
- wall-clock planning/rollout latency;
- paired discordances, exact McNemar test for pre-registered primary contrasts,
  and target-cluster bootstrap where appropriate.

### 9.5 Scaling summaries

- area under the performance-vs-log-data curve;
- fitted scaling slope with bootstrap interval, treated descriptively unless the
  fit is adequate;
- data required to match the historical ensemble;
- ID-to-unseen-combination and ID-to-unseen-category gaps;
- prediction-to-ranking and ranking-to-control transfer ratios;
- distance to simulator-ranked MPC.

Do not combine metrics into one headline score without also reporting every
component and its direction.

## 10. Fair comparisons

- identical data subset and split for D vs E in every cell;
- identical action-conditioned inputs and geometry where architectures allow;
- same candidate pool, IK/collision filtering, objective, executor, and
  replanning for MPC comparisons;
- same number of candidates and physical-future samples, with latency reported;
- fixed training-step and example budgets within a cell;
- parameter count and compute disclosed;
- simulator access limited to its declared upper-bound arm;
- no test root or closed-loop outcome used for model selection.

Two compute views should be reported: equal training examples and equal
training FLOPs/wall-clock. This prevents a larger model from appearing more
data-efficient merely because it received more optimization compute.

## 11. Promotion and stopping rules

### Offline promotion

A cell is eligible for MPC if it beats the historical ensemble on at least one
of the following while remaining within 10% on the other:

- support-change rotation error by at least 10%;
- ranking rho by at least 0.05 or regret by at least 10%.

It must also preserve ordinary-motion accuracy, pass physical-validity checks,
and use predicted rather than oracle modes.

### Closed-loop promotion

On the 96-scene panel, promotion to the full 480 benchmark requires:

- at least +5 net paired successes over the historical learned-WM controller;
- improved support-change success;
- no more than one additional object loss;
- a practical and explicitly reported planning latency.

### Adaptive interpretation

- If increasing X helps both models similarly, the bottleneck is data volume,
  not DiT architecture.
- If increasing C helps OOD while ID is flat, diversity is serving its intended
  role.
- If X helps prediction but not ranking, collect more matched siblings or change
  the decision objective rather than ordinary play.
- If ranking improves but MPC does not, inspect candidate coverage and contact
  execution with simulator-ranked MPC.
- If simulator-ranked MPC remains far below the desired success rate, world
  model improvements cannot close the gap; repair proposals/execution.
- If the ensemble dominates in the low-data regime and DiT crosses over only at
  high X/C, report the crossover rather than selecting one architecture
  universally.
- If no learned model improves after the full X/C diagnosis, close the phase
  with a supported negative result; do not add action generation.

## 12. Figures and tables

Required quantitative views:

1. prediction error vs log episodes for D and E, with mean and uncertainty;
2. ranking regret/rho vs log episodes;
3. ID, unseen-combination, unseen-instance, and unseen-category performance vs
   diversity level;
4. mode-transition confusion/recall and landing-face accuracy;
5. prediction improvement vs MPC success improvement;
6. success/loss/latency comparison against historical and simulator-ranked MPC;
7. a data-coverage matrix over mode transition and local contact-patch clusters;
8. a compact table of the fractional design, actual counts, seeds, compute, and
   promotion decision.

Every plot must state sample size, aggregation, and variability. Results prose
must compare against a named baseline and distinguish measured findings from
interpretation.

## 13. Qualitative evidence

For a frozen set of roots/scenes, render:

- measured simulator future alongside DiT and ensemble predictions;
- same-root siblings at X0.03 and X1 to show what additional data resolves;
- C1 vs C10 on an unseen combination;
- learned-WM MPC vs simulator-ranked MPC on the same candidate pool;
- honest cases where prediction improves but execution still fails.

Follow the repository video standard: immutable episode linkage, correct
contact/force channels, right-side state/goal information, native legible
resolution, and 1.0x simulation speed.

## 14. Operational discipline

- Record commands, hashes, manifests, exact counts, seeds, compute, promotion
  decisions, and failures in `docs/cross_effector_wm_4_2/RUN_LOG_42.md`.
- Maintain `RESULTS_42.md`, `REPORT_42.md`, and `HANDOFF_42.md`.
- Make every subset manifest immutable and nested by construction.
- Checkpoint model/optimizer/EMA/RNG/sampler state atomically.
- Use job arrays with bounded concurrency; monitor RAM, VRAM, temperature, and
  disk. Never terminate unrelated user applications or delete old artifacts.
- Cache tokenized segments by dataset hash, but verify that caches do not mix
  splits or data levels.
- Preserve all negative cells and stopped runs with explicit reasons.
- Before full 480-scene evaluation, freeze the promoted checkpoints and config;
  no further tuning on closed-loop outcomes.

## 15. Required deliverables

- nested X0.03/X0.1/X0.3/X0.6/X1 manifests and count audit;
- C1/C3/C5/C10 covering-design manifests and diversity audit;
- complete fractional-design registry with seeds and compute;
- DiT, matched-input ensemble, historical ensemble, and simulator diagnostics;
- prediction, mode, ranking, calibration, scaling, and closed-loop tables;
- uncertainty-aware plots and statistical tests for promoted comparisons;
- provenance-linked videos and QA report;
- full run log, results report, limitations, and handoff;
- final causal conclusion separating data volume, physical diversity, model
  class, proposal coverage, and execution bottlenecks.

## 16. Final completion condition

Phase 4.2 is complete when it can answer, with held-out evidence:

1. the minimum data scale at which each learned WM matches or exceeds the
   historical ensemble;
2. whether diversity helps beyond raw volume;
3. whether DiT or ensemble makes better use of that scale;
4. whether offline improvements translate into paired MPC success; and
5. how much remaining error lies above the world model in proposal generation
   and contact execution.

Do not claim that more data improves manipulation unless the improvement is
observed in held-out action ranking and closed-loop control, not merely in
training loss or closest-of-many prediction.
