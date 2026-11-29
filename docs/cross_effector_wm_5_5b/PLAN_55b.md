# Phase 5.5b plan: why are world-model prediction errors large, and how can they be reduced?

Written 2026-11-26 11:30 CET, before any 5.5b measurement. Extension of Phase 5.5 (docs/cross_effector_wm_5_5): same fixed system (xArm7, rigid screwdriver grasp, 1.02 kg wooden block of about 93 × 94 × 210 mm, 10 mm rail, finite table edge), same data and frozen models. Request: find the long-standing reason why learned dynamics (world-model, WM) predictions of primitive outcomes are large and how to improve them; target settled-end rotation error median < 15° and p90 < 25° (a maximum below 25° is too sensitive to isolated failures).

## Starting evidence (Phase 5.5, held-out Dev55 decisions, 943 groups, 10 871 simulated candidates)

| Model | Refinement rotation / position median | Face-change rotation median | Other motion rotation median | Face-change recall |
|---|---|---|---|---|
| No-motion baseline | 3.4° / 0.8 cm | 90.9° | 12.2° | 0 % |
| Full54 | 7.5° / 2.7 cm | 82.5° | 12.5° | 0.2 % |
| B-combined | 8.5° / 1.8 cm | 84.3° | 11.5° | 30.5 % |

The face-change median (≈ 84°) is close to one missed 90° tip; true flips are 413 of 10 871 candidates (3.8 %).

## Hypotheses (each with a decisive measurement)

- **H1 (implementation / labels)**: targets, frames or rotation decoding are wrong. Test: encode the true settled state with the training target code, decode with the inference code, and evaluate with the evaluation code; error must be ≈ 0. Also re-score errors modulo the block's symmetries (180° about each body axis; 90° about the long axis is a near-symmetry, 93 vs 94 mm).
- **H2 (unpredictable physics)**: the settled outcome is not a function of the planning-time state. Test: from saved decision states, re-execute recorded candidates (a) unchanged, (b) with small state perturbations (≤ 1 mm, ≤ 0.5°), 20 runs each, per primitive family; measure terminal spread and the fraction whose support face changes between runs.
- **H3 (train / inference input mismatch)**: the WM is trained on tokens built from the realized trajectory (realized, feedback-adjusted executor commands from the acquisition tick; the tool pose actually reached) but queried at planning time with the dry-run nominal commands and the intended pre-contact pose. Test: on held-out candidates that exist both as recorded decision groups and as branch episodes, predict with planning tokens, training-style tokens, and hybrids that swap one block (actions; tool pose). If training-style tokens give much lower error, the mismatch is a main cause.
- **H4 (classification vs regression)**: errors come from mode / landing-face classification, not pose regression. Test (oracle mode): use the mixture component of the true physical mode; also best-of-components.
- **H5 (optimisation / capacity / normalisation)**: the model cannot even fit small sets. Test: progressive overfit (1 state with its candidates, 10 groups, 100 groups, all) with planning-time inputs; training error should approach 0 on the first two.
- **H6 (observability)**: near-identical planning inputs lead to very different outcomes. Test: nearest-neighbour pairs in input space and their outcome differences; then add candidate variables (velocities, contacts, primitive parameters) where missing.
- **H7 (distribution shift)**: errors concentrate in some families or far from training data. Test: error by primitive family and by nearest-training-sample distance.

## Improvement step (only after diagnosis)

Train a planning-consistent outcome model on recorded decision groups (inputs exactly as available at planning time; targets = simulated settled ends), decomposed into P(motion mode), P(landing face | mode) and the terminal pose residual relative to the canonical pose of the landing face, with balanced batches for flips. Compare with Full54 / B-combined on held-out Dev55 groups (same metrics), then, if the gates pass, run one closed-loop Dev55 check with the same MPC.

## Gates

- Prediction: settled-end rotation error median < 15° and p90 < 25° on held-out candidates, reported separately for refinement, face-change and other motion; face-change recall reported with precision; refinement error compared with the no-motion baseline.
- Closed loop (if run): Dev55 success against B-combined under the same protocol; no sealed claim (Test55 is not reused for selection).

## Data, splits and outputs

Training: recorded decision groups and branch episodes from training roots (1000–1999: T0, T1 recovery, DAgger labels, aggregation). Held-out: Dev55 and ValPred55 groups (never trained on by any 5.5b model). Matched-token analysis (H3) uses T1 recovery groups (training roots, but never used to train any Phase 5.5 WM) and, as a check, Dev55 where branch data exist.

Code: scripts/v55b; outputs: results/phase_5_5b; docs: METHOD_55b, RESULTS_55b, DECISIONS_55b, RUN_LOG_55b, HANDOFF_55b (updated at least hourly); page and interesting_results/55b at the end.
