# Method — Opportunistic Manipulation: contact-guided play across simple effectors

Conclusion first: the pipeline is goal-free contact play (one prescribed effector per run) → one geometry- and contact-conditioned
ensemble world model shared across effectors → receding-horizon CEM-MPC that is the only component that ever sees a goal. A
multifinger teacher enters only as an optional, decaying density over *where and how* the cube was touched. All code is in
`src/opportunistic_play/`; every experiment is a CLI command (see RUN_LOG.md).

## 1. Task and scene (`envs/cube_scene.py`)
- **Cube**: one rigid body, edge 57 mm, mass 0.100 kg, uniform inertia, friction 0.6 (table 0.6, PhysX average). Six face colours in the
  body frame: +z white, −z yellow, +x red, −x orange, +y blue, −y green (3×3 stickers, dark grid lines; visuals only). Saved map:
  `common.FACE_AXES`; verified by `tests/test_cube_face_map.py` and by rendered screenshots (`assets/renders`).
- **Table** at z = 0 (always present). **Optional low step** (Stage 3 only): 160 × 60 × 15 mm box, centre (−0.10, 0.11 ± 0.01 m), kinematic.
  Stage 1/2 scenes contain no step collider at all.
- **Robot**: xArm7 + UFACTORY parallel-jaw gripper (`xarm7_cr`), base at (−0.56, 0, 0), arm PD stiffness 2000 / damping 200,
  10 Hz control, 500 Hz PhysX (`solver_position_iterations 15`).
- **Goals** (MPC only): `R_goal = R_axis(angle) · R_start` with classes yaw-90 (±90° about z), yaw-180, flip-90 (±90° about x or y:
  a side colour becomes top). Error is the full SO(3) geodesic angle (no symmetry quotient). Success: θ ≤ 30° (secondary ≤ 15°)
  held for 3 consecutive ticks (0.3 s) with the cube on the table. Fixed held-out start set: 10 declared (face-up, yaw, xy) states ×
  3 goal classes = 30 trials per condition (`planning/evaluation.py: EVAL_STARTS, goal_set`).

## 2. Effectors (`envs/effectors.py`)
| id | body | mount (TCP frame; z = approach, y = closing axis) | mass | protrusion beyond pad tips | aperture |
|---|---|---|---|---|---|
| `jaw` | bare gripper pads (closed box 32 × 65 × 67 mm) | — | 0 | 2.5 mm | commanded (−1 open … +1 closed) |
| `box` | YCB `004_sugar_box`, convex hull of the YCB collision mesh | asset x (49 mm) along TCP y, asset z (178 mm) along TCP z, centre at z = 0.059 m | 0.514 kg | 148 mm | fixed at 49 mm (masked) |
| `apple` | YCB `013_apple`, convex hull | identity, centre at z = 0.025 m | 0.068 kg | 61 mm | fixed at 76 mm (masked) |
Held objects are **fixed URDF links on `tcp`** (simulator fixed joint; self-collisions off), so they cannot be dropped or swapped.
Geometry descriptor: 96 surface points + normals in the TCP frame (the only effector information the world model receives,
besides an optional one-hot ID for the diagnostic model). Named working faces are used only to generate candidate motions.

## 3. Action interface (`envs/robot_controller.py`)
`a ∈ [−1, 1]^7` per tick: Δxyz (× 0.03 m), Δrotation vector (× 0.15 rad), jaw command (masked for box/apple). Passed to ManiSkill's
`pd_ee_delta_pose` controller; the arm realizes ≈ 60 % of a commanded delta within one tick (measured; `REALIZE`). Commanded
actions and realized TCP motion are both logged. Safety monitor: cube lost / flew, sustained robot force > 80 N, TCP outside the
workspace box → episode reset (counted).

## 4. Contacts (`contacts/extract.py`, `contacts/archive.py`)
Per tick, per pair (robot, table, step): impulse-weighted contact point and normal (world and cube frame), tangential relative
speed, speed of the cube's material point, surface travel of the contact point. Inferred mode labels with confidence:
impact (newly active), release, sliding (|v_t| > 3 cm/s), pivoting (|ω| > 0.5 rad/s and still contact point), rolling (|ω| > 0.5,
contact point travels), sticking (else), unknown (low confidence). PhysX reports normal impulses only; labels are kinematic
inferences, not ground truth. **Archive bins**: (54 cube surface patches × pair × mode), mode transitions per pair,
contact-conditioned cube rotation bins (6 signed body axes × 4 magnitude bins over 0.5 s windows), translation bins, and action
snippets that produced contact. Counts are events (bin changes), not frames; novelty = 1/√(1+n).

## 5. Goal-free play (`play/`)
Each round: propose K = 48 candidate 6-tick action sequences from generic families (approach a patch with any effector face whose
alignment keeps the approach axis near vertical, tangential push, radial push, twist, sweep, retract-recontact, perturbed archived
snippet, bounded random) → kinematic screen (workspace, table/step clearance of effector body points) → score →
softmax-sample (τ = 0.3; 20 % uniform) → execute the first 2 ticks → observe real contacts → update archive. An approach is kept as
a persistent intention until contact, arrival or a 60-tick timeout. Score
`w_c r_coverage + w_d r_dynamics + w_u r_uncertainty + w_T(t) r_teacher − w_s r_safety` with phase weights
acquisition (1, 0, 0, 2) → diversity (1, 0.6, 0.3, 2) → dynamics (0.5, 1, 0.3, 2) at 20 % / 55 % of the budget (earlier on progress).
`r_dynamics` and `r_uncertainty` come from the ensemble fitted on the data collected so far (refit every 2500 ticks, 3 members);
free-space motion earns nothing. Episodes: 200 ticks from a random flat cube pose (6 face-up classes, random yaw, ±5 cm).
**Teacher (optional)**: kernel density over (cube-frame contact point, outward normal, mode) of 1933 contact events from five
DexCanvas human cube demonstrations (MANO replay), scaled to 57 mm, weight 0.3 → 0 at half the budget. No hand trajectory, no
goal, no imitation loss. `--teacher none` makes the term identically zero.

## 6. World model (`models/`)
Ensemble of 5 MLPs (3 × 256, SiLU; stacked weights, one batched matmul per step) + a shared point encoder (per-point MLP → max pool)
over the effector points transformed into the cube frame with their signed distance to the cube. Inputs (cube frame of time t, 108
scalars): gravity direction, cube vertex heights, cube twist, relative TCP pose (6D rotation) and twist, jaw gap, effector proximity
summary, world-x axis, step geometry (presence, relative centre, size, top height), 3 contact tokens (active, point, normal,
mode one-hot, tangential speed, log impulse), action. Outputs (46): cube Δp, Δθ, next twist, executed TCP Δp/Δθ, Δgap, next
contact-mode logits per pair, log impulse per pair. Next-step contact tokens are **derived from the predicted geometry and
predicted modes** (nearest effector point → cube surface, lowest vertex → table, nearest vertex → step); no simulator query.
Loss: L1 on standardized regression targets (orientation weight 2) + confidence-weighted cross-entropy on modes + L1 on impulses,
plus a 5-step unrolled pose loss. Inputs clamped to ±6 σ, outputs bounded by physical per-tick limits. Train/val split by episode id.
Baselines: `WM-separate`, `WM-shared` (per-condition balanced sampling), `WM-shared-ID`, `WM-shared-no-contact`, persistence.

## 7. CEM-MPC (`planning/cem_mpc.py`)
Horizon 15 actions (1.5 s), execute 2, 128 candidates, 16 elites, 4 iterations. Population seeded by 25 % archived play snippets,
25 % geometry-feasible contact candidates (same generator as play), rest Gaussian around the shifted previous solution.
Cost: `min_k [θ_k/30° + 2·out_of_workspace] + 0.3·mean tail error after the best step (reach AND hold) + 0.02·Σ|a|² + 3·predicted
drop + 0.5·ensemble disagreement/0.1 rad`. Closed loop: real state → CEM over the learned ensemble → execute 2 real ticks → repeat;
the simulator is never called inside planning. Diagnostics: random-candidate policy (same proposals, no model), static policy,
persistence-model MPC.

## 8. Transfer (`transfer/sample_efficiency.py`)
Source jaw → target apple (box optional): arms `both` (jaw archive semantic bins + jaw WM init, apple fine-tuning with balanced jaw
replay), `wm_only`, `archive_only`, `scratch`, at matched apple budgets n ∈ {0 (zero-shot, OOD), 1000, 2500, 5000} ticks. Reported
against new-effector ticks and against total (jaw 10 000 + n) ticks.
