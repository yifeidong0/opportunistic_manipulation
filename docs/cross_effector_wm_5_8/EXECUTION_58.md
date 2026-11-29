# Phase 5.8 execution plan

**Purpose.** Select the world-model representation and architecture before the
large Phase 6 study. This phase is a small, reproducible gate for two questions:

1. Does a per-control-tick model (L1) improve planning over the current
   primitive-level outcome model?
2. Does explicit geometry conditioning, especially separate PointNet encoders
   for the target object, held tool, and fixture, improve prediction or closed
   loop transfer?

The phase must be completed quickly. It is a model-selection and interface
validation study, not the final 4-tool/10-object benchmark. The current
privileged structured state is allowed in this phase so that representation
and dynamics errors can be isolated from the partial-observation problem.
RGB-D/partial-observation distillation is a Phase 6 experiment.

## 1. Frozen reference and scientific rules

Phase 5.7 supplies two references that must be reproduced before comparing new
models:

- **Local reference:** Ours 5.6 controller with the C_all outcome model,
  reachability filtering, refinement candidates, hinge-aware cost, 2x pool,
  measured stop, and the original 24-decision budget. Use a newly frozen
  Phase-5.8 root suite; do not select the winner on the old Conf57 roots.
- **Cross-category reference:** the same controller with the Phase 5.7 joint
  MLP and joint DiT outcome models on the five-combination suite, with the
  unseen held-out combination evaluated only after model selection.

The 5.7 facts are context, not new claims: the fresh DIT_a result was 59/72
on Conf57, while cross-category DIT_J5 reached 92/120 on combinations a--e
and joint MLP reached 83/120. The 5.8 gate must test whether an L1 or geometry
variant preserves that level on new roots.

Freeze before training or evaluation:

- simulator, collision decompositions, friction and all physical parameters;
- candidate primitive library, IK pre-filter, workspace guard, cost weights,
  stop rule, decision/tick budgets and executor;
- root-level train/validation/test splits and all random seeds;
- success, loss, support-face and terminal-pose criteria;
- normalization statistics, point-cloud sampling and model parameter budget.

Every trajectory descending from one reset root belongs to one split. Do not
split individual candidate transitions from the same root across train and
test. Record the exact data hash, model hash and test-root manifest for every
arm.

## 2. Minimal staged experiment

### Gate A: one-pair data and interface smoke test

Use one existing box--screwdriver pair, one frozen grasp and the fixed narrow
fixture. Reuse the existing outcome labels and replay a small disjoint set of
primitive episodes to store the full per-tick trajectory needed by L1. Each
record must contain:

\[
(s_t,a_t,s_{t+1},m_t,m_{t+1},\Delta t),
\]

where the state includes object pose/twist, tool/TCP pose, support state and
executor context; $m_t$ is a contact-mode label. Store both successful and
failed candidates, including sliding, pivot loss, release and object loss.
Do not synthesize per-tick supervision from terminal labels.

Run the following six smoke arms on identical held-out roots:

| Label | Predictor | Geometry input | Planner use |
|---|---|---|---|
| O-MLP | current outcome MLP/ensemble | none or current C_all features | terminal candidate score |
| O-DiT | outcome DiT | same inputs as O-MLP | terminal candidate score |
| L1-MLP | per-tick MLP | same state/action inputs | 40-tick rollout and terminal score |
| L1-DiT | per-tick DiT | same state/action inputs | 40-tick rollout and terminal score |
| H-MLP | L1-MLP + outcome MLP | same inputs | L1 contact gate, outcome ranking |
| H-DiT | L1-DiT + outcome DiT | same inputs | L1 contact gate, outcome ranking |

The L1-only planner must predict a complete post-primitive state before the
next candidate is considered. The hybrid planner uses L1 for early contact
viability and mode consistency, then uses the frozen macro outcome predictor
for terminal ranking. The macro model is not recursively called as if it were
a full world model.

Smoke checks are pass/fail, not a significance study:

- tensors, units and coordinate frames agree with the executor;
- one-step and 40-tick rollouts are deterministic under a fixed seed;
- an L1 prediction can be converted into the same candidate-cost interface;
- no candidate from a test root appears in training;
- inference time fits inside one MPC decision interval or is explicitly
  reported as an asynchronous/CPU limitation.

If the per-tick labels cannot be reconstructed without terminal-only
assumptions, stop and report that limitation; do not call the outcome model an
L1 baseline.

### Gate B: geometry ablation on a small cross-category suite

Use three geometrically distinct tool--object combinations from the Phase 5.7
catalogue, with the fixture held fixed. Collect equal numbers of full
per-tick episodes per combination and use the same candidate/action budget for
all arms. Evaluate on new roots and on one held-out combination after the
in-domain selection is frozen.

Compare the following conditioning levels for both the best MLP and the best
DiT family:

| Label | Geometry representation |
|---|---|
| G0 | no explicit geometry; current pooled structured features |
| G1 | global geometry vector (J5g-style extents, mass and tool/grasp scales) |
| G2 | separate PointNet embeddings $z_o,z_t,z_f$ for object, tool and fixture |
| G3 | G2 plus the local predicted contact patch, normal/tangent and support patch |

Point clouds must be sampled in canonical local frames, while object/tool/
fixture poses remain explicit state variables. Apply the same point count,
augmentation, normalization and parameter budget to all G2/G3 arms. Include
occlusion, missing points and depth-noise augmentation only as a recorded
robustness check; do not mix it into the main privileged comparison.

The primary question is whether G2 or G3 improves held-out geometry transfer,
not whether it improves a single fixed fixture. With a fixed fixture, $z_f$ is
still retained to preserve the general interface; its value can be isolated
when fixture geometry is varied in Phase 6.

### Gate C: fresh confirmation and 5.7 non-regression

After Gates A and B, select at most two finalists by validation metrics before
looking at the confirmation roots:

- best L1-only model;
- best L1+outcome hybrid;
- best geometry variant only if it passes the offline transfer gate.

Run the finalists, O-MLP and O-DiT on a newly frozen confirmation suite with
the same task balance as Conf57. Include reorientation, repositioning and
repose; report face-change goals separately. Use the Phase 5.7 controller and
budgets unchanged.

The default non-regression rule is:

- aggregate success is no more than 3 trials below the relevant 5.7 reference
  on a 72-trial local suite, and no more than 5 percentage points below the
  cross-category reference;
- object losses do not increase by more than one trial;
- no task category drops by more than 10 percentage points without a clearly
  documented speed or safety trade-off;
- confidence intervals and paired root-level comparisons are reported. A
  small positive point estimate without a paired interval is not treated as a
  win.

If no L1 or hybrid arm passes, freeze O-DiT/MLP outcome planning for Phase 6
and record L1 as an unvalidated or negative hypothesis. If a hybrid passes but
L1-only does not, retain L1 as a contact viability verifier rather than making
it the sole long-horizon predictor.

## 3. Model definitions

### Current outcome model (O)

Input: the structured pre-action state, candidate primitive/action descriptor,
history and optional geometry representation. Output: terminal settled pose,
landing/support face and object-loss estimate. It ranks candidates but does not
provide a complete recursive post-primitive state.

### Per-step L1 model

Input: the same pre-action state and action at each control tick. Output:

- object pose/twist delta;
- tool/TCP relative state;
- contact-mode distribution;
- support contact and loss flags;
- calibrated uncertainty.

Train on fixed-length contact segments first. Keep the horizon and action
sampling consistent across examples; do not combine incompatible primitive
durations without an explicit duration token. Use teacher forcing for training
and scheduled/free-running rollouts only for validation.

### Hybrid L1+O model

At each candidate decision, L1 predicts the first contact segment and rejects
or downweights candidates with predicted no-contact, mode mismatch, imminent
loss or large uncertainty. The outcome model then ranks the surviving
candidates by terminal goal cost. After execution, the real/simulated state is
re-observed and the process repeats. This is the primary hierarchical test.

### MLP and DiT parity

Train MLP and DiT with the same data, target variables, geometry inputs,
training roots, normalization and approximate parameter count. Report training
time and inference latency. The DiT must not receive extra future information
or privileged labels unavailable to the MLP. If the DiT cannot fit the small
dataset, report that as a data/optimization result rather than silently
changing its target.

## 4. Metrics and diagnostic outputs

Offline metrics, evaluated on the same held-out candidates:

- one-step translation error (cm) and rotation error (degrees);
- 40-tick free-running endpoint error;
- contact-mode macro-F1 and transition confusion matrix;
- support-face-change recall and pivot/slip classification;
- candidate top-1 success recall, ranking regret and Spearman correlation;
- object-loss calibration (Brier score, reliability curve);
- model inference latency and peak memory.

Closed-loop metrics:

- success rate for reorientation, repositioning and repose;
- face-change success, terminal position/rotation error and object loss;
- decisions/ticks to termination, candidate rejection rate and planner latency;
- paired difference to O-MLP, O-DiT and the 5.7 reference.

Required artifacts under `results/phase_5_8` and `interesting_results/58`:

- immutable manifests for data, splits, seeds, code and checkpoints;
- L1 training curves and per-mode confusion matrices;
- predicted-versus-simulated per-tick and terminal rollouts;
- same-root videos comparing O, L1 and L1+O;
- geometry embedding/ablation plots and held-out-combination table;
- a final `DECISION_58.md` stating the selected Phase 6 model and the
  hypotheses that were supported, inconclusive or falsified.

## 5. Phase 6 handoff and later ablations

### Paper-facing technical highlight

The candidate technical contribution is a **hierarchical, geometry-conditioned
contact world model**: an L1 model predicts contact evolution at the control
tick, while an L2 primitive outcome model predicts the post-primitive physical
state used to compare longer actions. Contact-mode feedback closes the loop
between the two levels. This is a stronger and more precise claim than saying
that a terminal outcome network is a full world model.

The claim is conditional on evidence. Phase 5.8 must establish that the
hierarchy improves either held-out contact-transition prediction or closed-loop
planning while preserving the Phase 5.7 reference. If the result is only
non-inferior, the paper should present the hierarchy as a validated interface
and discuss where the gain is absent. If L1 is not useful, the clean technical
highlight remains geometry-conditioned primitive outcome planning, with
per-step dynamics reported as a diagnostic ablation.

Phase 5.8 must freeze, but not fully run, the large-study factors:

1. outcome-only versus L1 versus L1+outcome;
2. MLP versus DiT;
3. no geometry, global vector, PointNet geometry and PointNet+local patch;
4. L1 without contact-mode prediction versus L1 with contact-mode feedback;
5. L1+outcome without the L1 viability gate versus the full hybrid;
6. uniform, primitive-balanced, coverage-guided and transition-guided play;
7. fixed grasp versus diverse frozen grasps;
8. ID, held-out tool--object combinations and held-out geometry;
9. privileged state versus RGB-D/partial-observation distillation.

Only the first three factors are executed in 5.8. Data-collection and
partial-observation ablations must use the selected model and frozen protocol
in Phase 6. The paper's technical claim should be upgraded to a hierarchical,
geometry-conditioned world model only if the L1+outcome interface passes the
non-regression gate and improves at least one held-out contact-transition
metric; otherwise describe the result as outcome-model planning with an L1
diagnostic.

## 6. Execution order and resource policy

1. Snapshot the 5.7 code, checkpoints, root manifests and controller flags.
2. Build the minimal per-tick replay dataset and run Gate A smoke checks.
3. Launch only the six Gate A arms; use one GPU worker for DiT and bounded CPU
   workers for MLP/data conversion. Monitor VRAM, RAM and disk after each arm.
4. Run Gate B only after the L1 tensor/interface checks pass.
5. Freeze finalists, create new confirmation roots, and run Gate C once.
6. Write `REPORT_58.md`, `DECISION_58.md` and a Phase 6 configuration manifest.

Use `scripts/v58`, `results/phase_5_8`, `interesting_results/58` and
`docs/cross_effector_wm_5_8` for all new files. Checkpoint every training arm,
write records atomically, and stop surplus workers after each gate. Do not
delete earlier phase artifacts to create space, and do not alter 5.7 results or
reuse their test roots for model selection.
