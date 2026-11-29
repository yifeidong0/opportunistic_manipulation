# Phase 3.12 — One Interaction DiT as World Model and Planner

Status: execution plan, written before Phase 3.12 results.  Phase 3.11 and
3.11b records remain closed and immutable.  New code and artifacts belong in
`scripts/v312`, `src/opportunistic_play/phase312`, `results/phase_3_12`, and
`interesting_results/312`.

## 1. Objective

Test whether one geometry-conditioned Diffusion Transformer (DiT), trained by
masking different subsets of a common interaction-token sequence, can improve
contact-rich manipulation over the historical controller of record.  The same
checkpoint is evaluated in two inference modes:

1. **DiT-Plan:** jointly generates action chunks and physical futures from the
   current interaction and goal; no MPC candidate ranking.
2. **DiT-MPC:** acts only as a stochastic world model; the frozen historical
   MPC candidate generator, feasibility filters, costs, executor, and replanning
   loop use DiT samples in place of the ensemble-MLP prediction.

There is no learned L2 or task-success head in the primary experiment.  This is
the smallest causal test of whether tokenized, non-autoregressive, multimodal
prediction fixes the ranking failures observed in Phases 3.7--3.11b.

## 2. Evidence motivating the phase

- Phase 3.11b showed that scaling the existing MLP L1 from 874 to 7.18M ticks
  reduced held-out support-change error, but did not significantly improve
  closed-loop success after approximately 7k--70k ticks.  More of the same data
  is therefore not a sufficient intervention.
- Phase 3.7/3.8 conditional diffusion used an epsilon-MLP, not a Transformer.
  It did not beat the ensemble MLP and was not promoted.  Phase 3.12 must not
  describe itself as a retry of an already successful diffusion model.
- Phase 3.11 found that conditioning on the true tip direction greatly reduced
  endpoint error, while predicted mode conditioning did not improve control.
  This motivates temporal contact tokens and multimodal futures, but also makes
  same-start action ranking and closed-loop success mandatory gates.
- Transformer Transformer represents embodiment, state, action, and time with
  typed tokens and trains one DiT under multiple conditioning patterns.  Its
  reported datasets are vastly larger than ours: about 69M, 500M, and 2B time
  steps across its three design spaces.  Our current largest verified pool is
  7.18M ticks.  We borrow the representation and masking principle, not its
  claim of data sufficiency or evidence for discontinuous object flipping.

## 3. Frozen scope and comparison

### 3.1 Historical baseline

Use the exact Phase 3.9/3.10 historical anchor port (`anchor311`) as the
controller-of-record.  On FINAL311 it achieved 261/406 valid successes
(64.3%, 95% Wilson interval 59.5--68.8).  Before any Phase 3.12 evaluation,
record the exact controller/checkpoint hashes and reproduce a small prefix.
Do not silently substitute the 3.11 hierarchical controller or a later
development ablation.

### 3.2 Fixed across arms

- rigid frozen attachment within each episode; grasp pose varies across episodes;
- corrected decomposed object collision geometry and the same physics randomization;
- identical task manifest, episode cap, success gate, and validity rule;
- identical kinematic prefilter, full-tool swept collision checks, workspace
  guard, edge-risk rule, and contact-closed primitive executors;
- identical access to tool, grasp, fixture, table, and table-edge geometry;
- no evaluation start, goal, or outcome may enter training or model selection.

The DiT-MPC arm changes only the learned future predictor.  DiT-Plan is allowed
to generate actions because that is the hypothesis under test, but receives the
same feasibility filters, execution budget, and observation stream.

## 4. Interaction-token representation

Each training example is a fixed-capacity sequence of typed continuous tokens.
Every token carries a type embedding and, where applicable, object/part, time,
and relation IDs.

| Token group | Minimum contents |
|---|---|
| Context | gravity, table bounds, remaining budget |
| Object | point/patch geometry encoding, pose, twist, support face |
| Held tool | point/patch geometry encoding, pose, rigid grasp transform, exposed patch ID |
| Fixture | geometry, pose, height; explicit absent token |
| Contact history | pair ID, point, normal, impulse/force proxy, tangential speed, stick/slide/contact-loss flag |
| Robot history | TCP pose/twist and compact joint state |
| Action chunk | primitive family/parameters plus the corresponding nominal tool-motion samples |
| Future | object/tool states, contact tokens, termination and loss tokens at eight temporal anchors |
| Goal | desired object position/orientation and tolerance mask; never used by the future-prediction mask |

For the first controlled comparison, retain the existing geometry encoders and
project their outputs into tokens.  A patch-token geometry encoder is a
pre-registered follow-up only if the first model fails specifically on contact
localization.  This avoids confounding architecture with a new geometry model.

Use object-centric coordinates with gravity represented explicitly.  Global
yaw augmentation is valid only when every pose, action, fixture, table edge,
and contact token is transformed consistently.

## 5. Training examples and masks

### 5.1 Chunks

Build root-lineage-disjoint chunks from the verified Phase 3.8 pool and
compatible Phase 3.11 play.  A chunk contains recent history, one executable
action segment, eight future anchors spanning contact acquisition through
settling, and the complete tick record for auditing.  For long primitives,
anchors are phase-aware rather than eight adjacent ticks.  Never split one
root lineage across train and validation.

Balance batches over ordinary motion, contact without rotation, sliding,
pivoting, support change, release, and object loss.  Retain matched sibling
branches and perturbed success/failure boundaries as named subsets; do not
oversample them so strongly that ordinary dynamics regress.

### 5.2 One model, three conditioning masks

1. **Future mask (65%):** context, history, and action are known; future state
   and contact tokens are noised.  This trains the stochastic world model used
   by DiT-MPC.
2. **Action-and-future mask (25%):** context, history, and a hindsight achieved
   future/goal are known; action and intermediate future tokens are noised.
   This trains the direct DiT planner without task demonstrations.
3. **Configuration mask (10%, secondary):** target geometry, current state,
   goal, and observed transition are known; continuous grasp/fixture tokens are
   noised.  Discrete tool categories remain catalog candidates and are ranked,
   not diffused.  This mask is disabled in the primary control ablation if it
   reduces future-prediction quality.

Train a compact DiT first (approximately the small-model regime: hidden width
256, 8 blocks, 4 heads) with EMA and mixed precision.  Treat these as initial
engineering values, not paper claims.  Save optimizer/model/RNG state atomically
and record dataset hashes, token schema, splits, and normalization statistics.

## 6. Inference arms

### A. Historical best — Anchor-MPC

Exact controller-of-record with its original ensemble world model.

### B. DiT-MPC

The frozen anchor candidate generator produces the same candidate action
chunks.  For each candidate, DiT samples at least eight physical futures under
the future mask.  MPC ranks candidates using the frozen goal, time, edge, and
loss terms, replacing mean-only prediction with

\[
J = \mathbb E[d_g(s_H)]
  + \lambda_{\rm risk}\operatorname{CVaR}(\text{loss/risk})
  - \lambda_{\rm mode}P(\text{desired support change}).
\]

Execute the same bounded prefix and replan from measured state/contact.  Report
sampling latency separately; do not give DiT a larger candidate or time budget.

### C. DiT-Plan

Condition the same checkpoint on context, recent history, and the task goal;
noise action and future tokens; sample action--future pairs in parallel.  Use
goal-cost guidance only through predicted physical states, with no learned
success classifier.  Project or reject samples through the same IK, collision,
workspace, force, and action-range guards.  Select the lowest-cost feasible
sample, execute only its bounded prefix, observe, and resample.  This is a
closed-loop diffusion planner, but not MPC over the historical proposal pool.

### D. Diagnostic ablations

- deterministic Transformer with the same tokens and parameter budget;
- future-mask-only DiT, to test whether multi-mask training helps prediction;
- DiT-MPC scored by sample mean only, to test whether multimodal risk matters;
- no-history DiT, to isolate temporal contact history;
- simulator-ranked same candidate pool as an upper-bound diagnostic, not a method.

Run diagnostics offline and on the smoke panel only unless a result changes the
interpretation of a promoted primary arm.

## 7. Data sufficiency gates

Transformer Transformer's smallest reported dataset has roughly 9.6 times more
steps than our 7.18M-tick pool, and its largest has about 280 times more.  Do not
scale the network before checking data.

1. **Coverage audit:** report chunk counts, tool/object/grasp/fixture coverage,
   support changes, contact modes, and matched sibling groups for train/val.
2. **Learning audit:** compare train/validation denoising loss by mode and plot
   scaling on 10%, 30%, and 100% of existing data.  Diagnose underfitting versus
   irreducible/missing-input error.
3. **Conditional data expansion:** only if error is still improving at 100% and
   rare modes are data-limited, collect additional graph-guided/on-policy play
   with the frozen schema.  Prefer complete matched transitions around pivot,
   slip, release, and edge-flip boundaries over unstructured volume.  Target
   20M verified ticks first; do not launch a 69M-tick imitation of the paper
   without evidence that the 20M point improves ranking.

## 8. Validation gates

### Gate A — implementation sanity

- reconstruct held-out unnoised tokens within numerical tolerance;
- denoised rotations are valid and objects do not teleport below supports;
- action-mask samples pass declared action ranges and feasibility screening;
- multiple samples from a known boundary include distinct measured modes;
- inference fits the RAM/VRAM budget and has no NaN or OOM event.

Failure here blocks closed-loop evaluation.

### Gate B — offline physical prediction and ranking

Evaluate the same held-out roots with the historical ensemble, deterministic
Transformer, and DiT:

- free-running/chunk endpoint rotation and position error;
- support-change and non-support-change error separately;
- contact-mode and landing-face recall, NLL/Brier score, and calibration;
- same-start sibling-action Spearman correlation and top-1 regret;
- recall of simulator-successful actions in learned top-1/top-5;
- latency and memory per candidate.

Promotion to smoke requires either (i) at least 10% lower support-change error
without more than 10% regression elsewhere, or (ii) at least +0.05 ranking
correlation / 10% lower regret, plus physically valid samples.  The direct
planner must additionally generate feasible nontrivial actions in at least 80%
of audited starts.  These are development rules, not statistical claims.

### Gate C — stratified quarter smoke test

Freeze a hash-selected, task/ID/OOD/fixture-stratified quarter of the largest
480-scene benchmark: 120 scenes, seed 0, paired across all primary arms.  Run
Anchor-MPC, DiT-MPC, and DiT-Plan.  Report valid denominator, settled success,
support-change success, object loss, no-progress timeout, decisions, planning
latency, and exact paired discordances.

An arm is viable for full evaluation if it is stable, has no more than two net
additional object losses, and is not more than 5 net paired successes below the
anchor.  Promotion as an improvement requires at least +5 net paired successes
and no increase in object loss.  Keep all smoke records even if an arm stops.

### Gate D — full largest benchmark

If both DiT arms are viable, evaluate all three arms on all 480 scenes with the
frozen checkpoint and settings.  If one is catastrophically invalid, complete
enough paired trials to establish the failure and expand the viable arm plus
anchor.  Report ID, unseen-instance, unseen-category, position, yaw, and
support-change strata.  Use exact McNemar tests for the two pre-registered
primary contrasts (DiT-MPC vs Anchor-MPC; DiT-Plan vs Anchor-MPC) with Holm
correction, Wilson intervals, and target-cluster bootstrap as in Phase 3.11.

### Gate E — configuration selection, after primary control

On a declared finite catalog, compare predicted selection of tool category,
diverse rigid grasp pose, and optional low fixture against random, geometric
heuristic, historical WM selection, and simulator-ranked candidates.  Hold the
inner controller fixed.  Report selection accuracy/regret and achieved task
success; do not interpret a larger search budget as a better model.

## 9. Qualitative evidence

Produce provenance-linked videos under `results/phase_3_12/videos`:

1. measured simulator future beside 8 DiT samples and the historical ensemble;
2. same-scene Anchor-MPC / DiT-MPC / DiT-Plan rollouts;
3. successful and failed support changes with contact/mode timelines;
4. tool/grasp/fixture selections, only if Gate E runs.

Labels must distinguish measured simulation, model samples, and privileged
simulator ranking.  Select scenes by a frozen rule before viewing outcomes.

## 10. Resource and provenance discipline

- monitor free disk, RAM, and VRAM; Chrome and unrelated applications remain untouched;
- start with one compact GPU job; no concurrent large trainings;
- use checkpointed, resumable jobs and atomic JSON/JSONL records;
- every result stores git head, dirty-diff hash, data/split/schema/checkpoint
  hashes, controller definition, physics version, seed, start/finish, and exit;
- never delete or overwrite Phase 3.8--3.11b artifacts;
- no full evaluation while the checkpoint, mask mix, guidance scale, or cost is changing.

## 11. Completion criteria

Phase 3.12 is complete when:

1. the single DiT checkpoint and all three conditioning masks are auditable;
2. offline physical prediction and same-start ranking are compared with the
   historical ensemble on identical held-out data;
3. both inference modes have a paired 120-scene smoke result or a documented
   validity failure;
4. every viable primary arm has the full 480-scene result;
5. the central conclusion states separately whether DiT improved prediction,
   candidate ranking, and measured control;
6. artifacts and the RSS draft distinguish measured findings from planned claims.

