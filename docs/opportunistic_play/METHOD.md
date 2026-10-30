# Method — Opportunistic Manipulation: contact-guided play across simple effectors

Conclusion first: the pipeline is goal-free contact play (one prescribed effector per run) → one geometry- and contact-conditioned
ensemble world model shared across effectors → receding-horizon CEM-MPC that is the only component that ever sees a goal. A
multifinger teacher enters only as an optional, decaying density over *where and how* the cube was touched. All code is in
`src/opportunistic_play/`; every experiment is a CLI command (see RUN_LOG.md).

## 0. Generality (what is data, what is code)
Nothing in the method refers to a cube, a face colour, a particular tool or a step. The object is an `ObjectModel` built from geometry
(`objects.py`): a cuboid (`kind: box`, the 57 mm six-colour cube is the default instance) or any convex-ish mesh (`kind: mesh`, e.g. a
YCB scan). From the geometry it derives: surface patches (3×3 grid per face for a box, k-means clusters of hull surface samples for a mesh),
stable resting faces (merged coplanar hull faces whose polygon contains the centre of mass), the pose bins used for coverage (resting face ×
15° yaw × tilt class), the edges of the current top face and the resting face reached by rolling over each edge (the press-and-drag
primitive and its expected outcome), support extremes and a signed distance (world-model features). Effectors are meshes mounted on the
TCP with a declared transform, described to the model by surface points + normals; fixtures are a list of static boxes. The same code ran
unchanged on the cube and on the YCB foam brick (`--object mesh:061_foam_brick`, `results/oplay/gen/`). Known limits: hull-based face
extraction merges scanned faces imperfectly (4 of 6 faces found on the wood block), the fixture feature slot holds one box, and the
world model is trained per object (an object descriptor input is the obvious next step; see RESULTS.md).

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

## 5. Goal-free play (`play/`) — v2: cover as many cube poses as possible
The primary drive is **object-pose coverage**: visit as many cube orientations and resting-state transitions as possible, with
contact-bin coverage as the secondary drive. Cube pose is discretised as (face down ∈ 6) × (yaw of the resting cube in 15° bins ∈ 24) ×
(tilt class flat / tilted / on-edge); the 144 flat bins are the "SO(3) coverage" denominator, the 24 (down, front) pairs are the
resting states, and a change of the down face is a **flip** event (`contacts/extract.cube_pose_bin`, `archive.update_pose`). Bonuses:
new orientation bin 1/√(1+n) (×1.5 for tilted/on-edge bins), new resting state 1/√(1+n), new down-face transition 2/√(1+n).

Each round: propose K = 48 candidate 6-tick action sequences from generic families usable with any effector geometry (approach a patch
with any face whose alignment keeps the approach axis near vertical and push / press; **press-and-drag**: press the end face 3–6 mm onto
the top face 8–16 mm inside one of the four top edges and drag 5–7.5 cm outward over that edge while descending (0.5–0.85 × drag), which
tips the cube 90° about the bottom edge under the drag direction for all three effectors (verified by a scripted sweep); tangential
push, radial push, twist, sweep, retract-recontact, perturbed archived snippet, bounded random) → kinematic screen (workspace, table/step
clearance of effector body points) → score → softmax-sample (τ = 0.3; 20 % uniform) → execute 2 ticks → observe → update archive.
Every candidate declares its **expected qualitative outcome** (none / push / yaw / flip with the expected down face), computed from
geometry only; its pose-novelty score is the archive novelty of that expected pose (and of the flip transition). Once an ensemble exists,
the predicted end pose of each candidate replaces the geometric expectation (max of the two), and the predicted contact-conditioned
rotation bin novelty and ensemble disagreement are added. Free-space motion earns nothing.
A chosen candidate becomes a persistent **intention**: its world-frame waypoints are re-planned from the current pose every round, the
waypoint index advances as waypoints are reached, and the intention ends at its completion rule (robot contact for approaches; motion
finished for presses/drags/sweeps/pushes) or after 70 ticks.
A fourth coverage term counts **joint configurations**: (object pose bin, contacted object patch, effector approach-direction bin (10
canonical directions), fixture-contact flag); each new configuration pays 1/√(1+n), and a candidate's expected configuration (its expected
pose, target patch, final approach axis, expected fixture contact) is scored with the same novelty (`r_config`, weight 0.8). This spreads
play over object–effector–environment–end-effector combinations rather than over object poses alone.
Score `w_c r_contact-bins + w_p r_pose + w_x r_config + w_d r_dynamics + w_u r_uncertainty + w_T(t) r_teacher − w_s r_safety`, phase weights
acquisition (1, 1, 0, 0, 2) → diversity (0.8, 1.5, 0.5, 0.3, 2) → dynamics (0.4, 2, 0.8, 0.3, 2) at 20 % / 55 % of the budget (earlier on
progress); family mixtures per phase in `play/curriculum.py`. Episodes: 200 ticks from a random flat cube pose (6 face-up classes,
random yaw, ±5 cm); safety stop on sustained robot force > 80 N, lost cube or workspace exit.
**v1 (archived as a baseline, `results/oplay/v1_contactbins/`)**: contact-bin novelty only, no press-drag, intention until contact. It
never flipped the cube in 10 000 ticks per condition (robot contact 8–12 % of ticks; the user noticed this from the clips).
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
plus a 5-step unrolled pose loss, plus a binary cross-entropy on a learned **motion gate** ("the cube moves this tick") that multiplies the
cube increments (hard-thresholded in rollouts so a resting cube stays exactly at rest). Inputs clamped to ±6 σ, outputs bounded by physical per-tick limits. Train/val split by episode id.
Baselines: `WM-separate`, `WM-shared` (per-condition balanced sampling), `WM-shared-ID`, `WM-shared-no-contact`, persistence.

## 7. CEM-MPC (`planning/cem_mpc.py`)
Horizon 15 actions (1.5 s), execute 2, 64 candidates, 12–16 elites, 3 iterations (reduced from 128 × 4 for CPU time). Population seeded by 25 % archived play snippets,
25 % geometry-feasible contact candidates (same generator as play), rest Gaussian around the shifted previous solution.
Cost: `min_k [θ_k/30° + 2·out_of_workspace] + 0.3·mean tail error after the best step (reach AND hold) + 0.02·Σ|a|² + 3·predicted
drop + 0.5·ensemble disagreement/0.1 rad + 2·predicted effector–object distance at the horizon end (m)` (the last term is goal-agnostic
approach shaping: it only breaks ties when no candidate is predicted to move the object). In rollouts the TCP pose is advanced
kinematically from the commanded delta (realized fraction 0.6); the object state comes from the learned ensemble. Closed loop: real state → CEM over the learned ensemble → execute 2 real ticks → repeat;
the simulator is never called inside planning. Diagnostics: random-candidate policy (same proposals, no model), static policy,
persistence-model MPC, and an **oracle-simulator MPC** (the live simulator rolled out from a saved state as the model, 16 candidates × 2
iterations; separately labelled upper bound on what the proposals and search can physically achieve — never the headline method).

## 8. Transfer (`transfer/sample_efficiency.py`)
Source jaw → target apple (box optional): arms `both` (jaw archive semantic bins + jaw WM init, apple fine-tuning with balanced jaw
replay), `wm_only`, `archive_only`, `scratch`, at matched apple budgets n ∈ {0 (zero-shot, OOD), 1000, 2500, 5000} ticks. Reported
against new-effector ticks and against total (jaw 10 000 + n) ticks.


## Phase 2.1 additions (2026-10-30, branch `oct_30_cross_effector_wm_2_1`)
- **Contact-constrained rollout TCP** (`models/features.py: compose(tcp_mode="projected")`): the kinematically advanced effector is pushed
  out of the predicted object beyond a 4 mm penetration cap along the nearest surface normal and kept above the table. Training is
  unaffected (teacher-forced one-step and short unroll); only rollouts use it.
- **Pessimistic scoring** (`planning/cem_mpc.py: risk_mode=cvar`): per-member reach-and-hold costs, mean of the worst 40 % of members,
  plus a no-progress penalty (`skill_mpc.py`) so that a zero-risk no-motion primitive cannot win by default.
- **Skill-level MPC** (`planning/skill_mpc.py`): candidates are whole primitives from the play generator with their waypoints and
  expected outcomes; the model rolls out the post-navigation core from the pre-contact pose (navigation is free-space motion that
  cannot move the object); the chosen primitive runs as a persistent intention with the play rules (completion, stall, timeout) and a
  prediction-violation abort. Modes: model / template (geometric expected outcome only) / random / oracle (closed-loop simulator).
- **Generator v3** (`play/candidate_generator.py`): tilted edge press for press-drag (the lowest effector point is placed on the press
  point, so large flat tools press locally), `step_climb` (push onto the fixture; honest expected outcome = fixture contact), stronger
  preference for drags toward an adjacent fixture, continuation screen tolerant of already-realised penetration, longer press timeouts.
- **Feasibility- and fixture-aware transfer** (`contacts/archive.py: transfer_mode=v2`): the transfer bonus for an outcome decays with
  this effector's failed attempts at it (intentions whose expected flip did not happen), and fixture-contact outcomes achieved by other
  effectors are rewarded for effectors that have not touched the fixture.
- **Event-level model diagnostic** (`reporting/flip_recall.py`): recall / false-positive rate of predicted resting-face changes in
  16-step open-loop rollouts with the real executed actions, on held-out or test-only play.

- **Decision recording (added for the planner plots).** `SkillMPC(record=True)` keeps, per decision, the env tick, every proposal's predicted error curve, cost, family and expected outcome, the picked index, and at the end of the intention the end reason, tick and realised error. `--record-trials N` records the first N trials; `reporting/mpc_decisions.py` compacts the traces for the page.

## Phase 2.2 additions (2026-10-30, branch `oct_30_cross_effector_wm_2_2`)
- **Generic contact-screw primitive** (`play/generic_primitives.py`). One parametrised primitive replaces the named families: object-surface
  point s, approach direction a (inward normal tilted ≤ 0.8 rad), effector face chosen for a reachable TCP pose (tool axis within 45° of
  vertical), standoff 25 mm, contact depth δ (3–30 mm, ≤ 8 mm for downward presses), post-contact linear motion v (mix of into-object and
  tangential, horizontal or descending), length L, speed cap, optional angular motion (axis w, angle φ), and a second leg of three generic
  kinds: continue (bent direction), maintain (push along the measured object–environment contact normal), re-contact (lift, re-approach at
  another surface point, push). All parameters live in the object body frame. Candidates are screened kinematically only. No outcome is
  declared; the expected effect, when any, comes from the effect library.
- **Effect library** (`play/effect_library.py`). Every executed primitive is a record: parameters, effector, gravity in the body frame,
  effector shape (protrusion, lateral radius), the measured effect (rotation axis in the start body frame, angle, body-frame translation,
  fixture contact, resting-face change, peak robot force, status) and the contact-graph transition (robot–object, object–fixture,
  support face before / after). Effect bins: rotation axis (6) × angle (5) × translation (3) × fixture (2). kNN over (parameters, gravity,
  shape) predicts effects for play scoring; goal-directed retrieval returns records whose measured effect applied at the current pose
  minimises the goal error, matched on the start contact state and excluding records that failed earlier in the episode.
- **Play**: candidates = random parameters, perturbed rare-bin records of this effector, records transferred from other effectors;
  intrinsic score adds the kNN effect novelty and predicted pose novelty. `--init-library` seeds a new effector with earlier libraries.
- **Planner**: `propose_goal` = retrieval + perturbed retrieval + random parameters; scoring = ensemble world model (unchanged) +
  empirical effect prior (expected error of the retrieved effect, weighted by predicted motion probability, force penalty). Library-only
  selector = prior without the model. Execution: hold at goal (≤ 12°), residual-based stuck test for unreachable waypoints, generic
  force reflex (back the tool off when the measured robot force exceeds 45 N; evaluation and play).
- **Skill-effect model** (`models/effect_model.py`, tested, not used): ensemble regressor from parameters to terminal effects; not predictive
  on held-out records (FAILURES F4).
- **GPU training**: `OPLAY_DEVICE=cuda` in the trainer (model, dataset and loop device-aware; checkpoints CPU-loadable); env `opman_gpu`.
- **Long-horizon goals**: `--goals long` = flip180 and flip90+yaw90 at 400 actions, a separate evaluation group.
