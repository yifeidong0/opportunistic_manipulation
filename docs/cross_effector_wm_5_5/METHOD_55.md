# Phase 5.5 method

Updated: 2026-11-26 06:58 CET. Status: final for this phase (all components below were executed unless marked otherwise). This document describes what is implemented and executed; planned components are marked **planned**. The authoritative plan is [PLAN_55.md](PLAN_55.md).

## Question

Can a privileged simulator teacher make two state-based learners succeed at the same tool-use tasks: (A) a goal-conditioned Diffusion Policy that outputs native robot commands, and (B) a learned dynamics model used by MPC? Phase 5.4's learned MPC (Full54) succeeded in 108 / 288 sealed trials against 208 / 288 for the simulator selector, with physical losses and final-pose misses dominating its failures.

## Fixed system (unchanged from Phase 5.4)

xArm7 holding a Phillips screwdriver in a rigid grasp (`043_phillips_screwdriver:g0`); a YCB wooden block (`036_wood_block`, about 93 × 94 × 210 mm, 1.018 kg); a 10 × 10 × 300 mm rail at (0.09, 0.02, 0.005) m, yaw 90°; finite table edge at y = −0.22 m. PhysX CPU, 500 Hz physics, 10 Hz control. Registry hashes: results/phase_5_5/registry/contracts55.json.

**Native action interface (audited in Gate 0).** `pd_ee_delta_pose`, a ∈ [−1, 1]^7. Channels 0–2: end-effector translation increment, scaled by 0.03 m; channels 3–5: rotation-vector increment, scaled by 0.15 rad; both in the controller frame `root_translation:root_aligned_body_rotation`; increments are applied to the **measured** end-effector pose (use_target False), converted to joint targets by IK. Channel 6 (jaw) is overwritten by the environment (rigid grasp), so learned policies output 6-D commands. The logged command is the post-reflex command passed to `env.step`.

**Tasks and success (Phase 5.4 rules).** Reorientation (even roots: yaw-only, 30–90°; odd roots: 90° support-face change), reposition (centre-of-mass displacement 5–15 cm; rotation loose, ≤ 45°), repose (odd roots: face change + yaw + planar target; even roots: yaw + 5–12 cm displacement). Success: rotation ≤ 15° and position ≤ 3 cm where scored, measured after 30 zero-command hold ticks, without physical object loss. Physical loss: settled centre of mass moved > 12 cm vertically, crossed the table edge, or left a 0.6 m radius. Executor endpoints such as tool-contact loss and safety aborts are logged separately and are not losses.

## Teacher

**T0** (frozen Phase 5.4 full-pool one-step simulator selector, `scripts/v55/mpc55.py --arm sim --pool full`). At each decision, every candidate of the full pool (8 library draws, 3 table pivots, 2 route-stage proposals, 2 edge flips while a face change is needed, 2 goal-directed yaw arcs and 2 slides after it) is simulated from the saved decision state with the shared executor (navigate, acquire, core motion, release, settle) and ranked by the settled-end stage cost. The best candidate is then executed from the same restored state. Privileged: it uses simulator futures.

**T1** (selected 00:46 on Dev55 repose; `scripts/v55/mpc55x.py --max-decisions 24 --refine-multi --sel-cost hinge`). Same simulator selection and executor as T0, with three changes:

1. *Extended-decision protocol*: up to 24 decisions for every goal kind; the tick caps (900 / 1 200 / 1 500) are unchanged. The same protocol is applied to every MPC arm compared with T1 (T0ext, Full54ext, Route B).
2. *Multi-scale refinement candidates* once no face change is needed: goal-directed slides with push length 0.35 / 0.6 / 1.0 × the remaining planar distance (5–120 mm, triggered above 1 cm), two contact draws each, and four goal-signed yaw arcs above 5° yaw error. Gate 0 showed that commanded slide lengths overshoot (an 8 mm command moved the box 6–110 mm), so several scales are offered and the simulator picks by outcome.
3. *Tolerance-aware selection cost*: max(rotation − 6°, 0) + w × max(position − 1 cm, 0) (reposition: 2 × max(position − 1 cm, 0) + max(rotation − 40°, 0)) + 180 × physical loss + the preparation term, plus 0.1 × the Phase 5.4 cost as a tie-break. Once one error is inside its margin, the teacher stops trading the other for it. Success criteria are unchanged.

Depth-2 search (the Phase 5.4 two-step oracle) is not part of T1 so far.

## Data stores (implemented for T0)

Per teacher trial (`--record --log --branch-out`):

- **D_demo**: per-state logs with object/TCP pose and velocity, joint positions, contact tokens, the native command applied at that state, phase, decision index and a restore flag at every primitive start (`root_XXX_log.npz`); goal and root snapshot (`_goal.pt`, `_root.pt`, `root_sha`).
- **D_cf**: every simulated candidate at every decision, as play-format episodes (branch store) plus decision-level groups of model inputs and simulated settled outcomes (`root_XXX_dec.npz`, `_snap.pt`).
- **D_recovery**: trials with one labeled sub-optimal, non-lost executed candidate (`--recover-at`), followed by teacher continuation.

## Route A: goal-conditioned action-chunk policies (implemented; first models trained)

`src/opportunistic_play/phase55/dp55.py`, `scripts/v55/dpdata55.py`, `scripts/v55/traindp55.py`, `scripts/v55/dprun55.py`.

- **Observation per tick (113-D)**: object centre of mass, 6-D rotation, linear and angular velocity; TCP position, 6-D rotation and velocities; 7 arm joint positions; current contact tokens for robot/table/rail pairs (51); goal offset in the plane, relative rotation (6-D and rotation vector), goal rotation, flags (position scored, goal needs a face change, face change still needed now), goal kind, remaining tick budget. History of 4 ticks.
- **Action**: a chunk of 16 six-dimensional commands; 2 are executed before re-planning.
- **Diffusion Policy**: conditional 1-D U-Net (channels 64/128/256, FiLM conditioning on the flattened history), 100-step DDPM training with epsilon prediction (x0 prediction available as a variant), 10-step deterministic DDIM sampling, EMA weights; 5.2 M parameters; 34 ms per chunk on one free CPU thread (137 ms under full simulator load). One chunk is drawn per re-plan. Training: AdamW, batch 512, learning rate 3e-4 with 500-step warm-up and cosine decay; observation normaliser fitted on training windows with a 0.01 scale floor and ±8 clipping.
- **BC control**: MLP with a 5-component Gaussian mixture over the flattened chunk; inference uses the mean of one sampled component.
- **Positive windows**: states of successful teacher trials; windows overlapping a labeled perturbation are excluded; recovery suffixes are the states after it. Train/validation split by ancestor root.
- **Closed loop (policy harness)**: same roots, goals, loss rule, stop-and-hold thresholds and success rule as the MPC arms; the policy samples one 16-command chunk every 2 ticks. Common safety layers, each counted as an intervention: the execution force reflex (MedianReflex, as in the teacher's executor); a workspace reflex that replaces an outward translation command by a 0.5 inward command when the tool is beyond the x / y workspace limits or the z ceiling (registered 01:10, DECISIONS D18); a 5-tick zero-command pause on sustained-force safety events. Execution is uninterrupted (no state restores). The stop-and-hold rule is checked every tick once the object is at rest (|v| < 0.02 m/s, |ω| < 0.15 rad/s).
- **Variants**: A-DP-S (successful T0 trajectories, D1); A-DP-SR (same window count, demonstrations subsampled by episode plus T1 recovery episodes, D2; recovery windows start after the labeled perturbation); A-DP-DA (adds one policy-DAgger round); A-BC (Gaussian-mixture control on the A-DP-S data). Matched comparisons use the same 20 000-step schedule stopped at step 13 600.
- **Policy DAgger** (one round, executed): A-DP-S rolls out on training roots 1300–1329 per task and saves its states every 40 ticks plus the final state of every failed, non-lost trial; up to 120 states are selected (failed end states first, then uniform); T1 continues from each (`mpc55x.py --start`, at least 400 ticks of label budget); successful continuations become positive windows (source 'dagger'). Teacher labels never count as learner successes.

## Route B: learned dynamics for MPC

All models: 5-member MLP ensemble (512 × 3), inputs = planning-time state tokens, causal history, the executor's nominal command contract (with a missing-contract mask), the candidate descriptor and primitive tokens; targets = 40-tick trajectory and settled primitive end (pose, duration, speed, physical loss, end contacts, support face); 6 000 steps, batch 128, AdamW, lr 2e-4 (scripts/v55/train55.py = Phase 5.4 trainer + optional terms). MPC scoring and pools are those of mpc54 (mean predicted stage cost + 180 × p(loss)).

- **B-newdata (data-only control, trained)**: the Full54 recipe (settled-end head, primitive tokens) on Balanced54 play plus T0 teacher branch stores: 7 757 training episodes vs Full54's 8 344 (−7 %).
- **B-mode**: + mixture decoder over five physical modes (no motion, planar, yaw, face change, loss) with mode-specific settled-end outputs.
- **B-combined**: B-mode + small-motion precision weight (terminal pose loss × 4 for modes 0–2) + same-root goal-cost ranking loss (weight 0.5; 8 recorded T0 decision groups per step; true goal plus 2 relabeled yaw / planar / tilt goals; pairs with simulated cost gap > 5; temperature 10).
- **Dynamics aggregation** (one round, executed; scripts/v55/bagg55.sh): the B-newdata MPC (24 decisions) ran on training roots 1400–1411 per task with every candidate at each visited decision simulated and stored (`--rank-all --branch-out`); **B-final** = the B-combined recipe retrained on the B-newdata data plus these branches (15 928 episodes) and with their decision groups added to the ranking loss.
- **Decision protocol**: chosen per learned model on Dev55 between the Phase 5.4 limits and 24 decisions (DECISIONS D24).

**Offline evaluation** (scripts/v55/wmoff55.py): held-out Dev55 teacher decision groups; per-candidate settled-end errors split into refinement / face change / other; flip precision and recall; loss Brier score; same-root ranking under the true goal.

## Evaluation protocol

- **Same roots and goals for every controller** (mpc55 / dprun55 share the root and goal random streams; per-trial `root_sha`).
- **Success** as in Phase 5.4; failure classes by scripts/v55/fail55.py (physical loss, wrong face, unintended face change, precision miss within 2× tolerance, no progress, other).
- **Paired statistics**: exact sign test on discordant pairs; root-clustered bootstrap (resampling roots across the three tasks).
- **Sealed Test55**: roots 500–595; primary panel = the predeclared common prefix 500–547 (144 trials per arm) completed by every arm; outcomes read only after every arm completed it; models frozen at 05:00 (registry/frozen55.json).
- **Decision protocol per learned MPC model** chosen on Dev55 (DECISIONS D24, D27, D29).

## Evaluation panels

Frozen in results/phase_5_5/registry/panels55.json (salt 5590): Smoke55 (8 roots × 3 tasks), Dev55 (24 × 3), ValPred55 (64 decision roots), RecoveryDev55 (24 disturbed states), Test55 (96 × 3, sealed).
