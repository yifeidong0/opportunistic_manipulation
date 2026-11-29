# Phase 5.5b method

Updated: 2026-11-26 12:05 CET. Diagnostic extension of Phase 5.5; plan and hypotheses in PLAN_55b.md. The physical system, tasks, success rule, executor and MPC are those of Phase 5.5 (docs/cross_effector_wm_5_5/METHOD_55.md).

## What "world-model prediction" means here

For each candidate primitive at a decision state, the learned model predicts the **settled end** of executing it (after release and settling): the block's centre of mass, its rotation, and the probability of physical loss. The MPC ranks candidates by the goal cost of these predictions. Errors are the geodesic rotation error (degrees) and planar centre-of-mass error (cm) to the simulated settled end of the same candidate from the same saved state. Candidates are grouped by their true outcome: **refinement** (true settled motion < 2 cm and < 10°), **face change** (the support face changes), **other motion**, and **lost**.

## Diagnostics

- **Matched candidates (H1, H3, H4)** — scripts/v55b/wmdiag55b.py. A candidate simulated by the teacher exists twice: in the recorded decision group (the inputs the MPC built at decision time) and as a branch episode (the realized trajectory, from which the Phase 5.4/5.5 trainer builds its inputs). For 4 000 such candidates (T1-recovery data, never used to train a Phase 5.5 world model), each model predicts from the planning inputs, from the trainer's inputs, and from hybrids that swap one block: history (masked in training at the decision tick), executor commands (dry-run nominal at planning vs realized feedback-adjusted in training), state and tool pose (intended pre-contact pose vs realized), descriptor, primitive tokens. The same script audits label round trips, evaluates the mixture component of the true physical mode, the best of all members × modes, and errors modulo the block's symmetries (180° about each body axis; 90° about the 210 mm long axis is a near-symmetry because the cross-section is 94.4 × 92.8 mm). Summary: scripts/v55b/diagan55b.py.
- **Physical predictability (H2)** — scripts/v55b/predict55b.py. 120 recorded candidates (40 per outcome class) are re-executed from their saved decision snapshot (canonical restore, as every MPC simulation): once with the recorded (5-decimal) parameters, and 16 times with the block nudged in the plane (dx, dy ~ U(−1, 1) mm, yaw ~ U(−0.5, 0.5)°).
- **Progressive overfit (H5)** — scripts/v55b/pc55b.py with `--subset N`: training error on 1, 10 and 100 decision groups.
- **Observability and shift (H6, H7)** — scripts/v55b/obs55b.py: nearest neighbours in the normalised planning-input space (pairs from different decisions) and how often their outcomes diverge; nearest-training distance of held-out candidates and error by distance quartile (scripts/v55b/pcan55b.py).

## Planning-consistent outcome models (improvement)

scripts/v55b/pc55b.py. Training data are recorded decision groups only (training roots: T0, T1 recovery, aggregation, DAgger labels; 19 949 candidates in 1 658 groups), with exactly the inputs the MPC builds at decision time (Predictor54's token construction, flattened as Ens54.flat with primitive tokens). Ensemble of 3 MLPs (512 × 3), AdamW, 6 000 steps.

- **term head (control)**: settled centre-of-mass offset and rotation relative to the decision rotation (both in the candidate frame), plus a loss logit — the Phase 5.4 terminal parameterisation, trained on planning inputs.
- **face head (decomposition)**: P(physical mode), P(landing face among the 6 body faces), and per landing face the residual rotation from that face's canonical pose (the decision rotation tipped by the minimal rotation that puts the face down) plus the centre-of-mass offset; face-change candidates up-weighted to 25 % of each batch. Optional prior correction at inference (`pc55b:<dir>:<ratio>`): every face-change probability multiplied by the odds ratio of the true flip rate (3.3 %) to the batch flip rate (25 %), ratio 0.103, then renormalised.
- **Closed loop**: scripts/v55b/mpc55b.py wraps the unchanged Phase 5.5 runner (mpc55x) with a predictor adapter; the face head enters the MPC's mixture scoring (expected stage cost over landing faces + 180 × p(loss)). Dev55, full pool, 24 decisions, the same roots and goals as B-combined.
- **Landing-face data scaling**: scripts/v55b/flipdata55b.sh records full teacher candidate groups (T1) on new odd training roots 1501–1649 with face-change goals; the models are retrained with these groups added.
