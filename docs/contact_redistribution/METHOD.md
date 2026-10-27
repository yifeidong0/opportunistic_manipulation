# Method: functional contact redistribution for a jaw gripper, grasped tools and the environment

Updated 2026-10-27 08:45: **§11 describes the geometry-general contact-transfer (GCT) stage (`src/bdex/gct`), which replaces the box-specific planner of
§3–§10 for new work** (report `docs/gct/REPORT.md`, log `docs/gct/RESULTS_GCT.md`). Earlier: 2026-10-25 21:10 (orientation goals, DexCanvas teachers, wrench priors, compliant pushing, evaluation protocol; **§10: the (W, V, M)
constraint-transfer stage, which supersedes the function-label priors of §5.2 as the transfer mechanism**); results in `RESULTS_WVM.md` (WVM stage),
`RESULTS_DEXCANVAS.md` and `RESULTS_ZH.md`, current status in `HANDOFF.md`.

This note is the method section for the `contact-redistribution` branch, written in paper style and matched to the
code in `src/bdex/contact_redistribution/` (file names in brackets). Quaternions are wxyz; `T_XY` is the pose of Y in X.
Frames: `world` (z up, table top at z = 0), `object` (cuboid body frame, x along L, y along W, z along H, origin at the
centroid), `tcp` (student tool-centre-point, z = approach direction pointing down, y = jaw closing axis), `tool`
(grasped tool body frame).

## 1. Problem

A rigid cuboid B with dimensions (L, W, H) and mass m rests upright on a table next to a vertical wall. Its footprint
edges exceed the usable jaw opening of the student gripper (8.9 cm), so B cannot be grasped. Given a demonstration of a
multifinger hand reorienting a similar object in the air, the student must produce and execute a plan that brings B
from its start yaw ψ₀ to ψ₀ + Δψ* (Δψ* = 90° or 180°) using only contact, with a different contact strategy than the
hand (jaw pads or a grasped tool as the active contact, table and wall as passive contacts).

Let x_B = (p_B, q_B, v_B, ω_B) be the measured state of B. Success is a predicate on the measured state only
[`envs/cube_contact_transfer.py: evaluate`]:

    |wrap(ψ(q_B) − ψ_goal)| ≤ 10°,  ‖p_B,xy − p_B,xy(0)‖ ≤ 8 cm,  tilt(q_B) ≤ 5°,
    ‖v_B‖ ≤ 0.02 m/s,  ‖ω_B‖ ≤ 0.2 rad/s,  f_robot→B < 0.5 N,  held for 0.5 s,

with physics gates that mark an episode as failed: ‖v_B‖ > 2 m/s (explosion), any contact force > 80 N (unsafe
impulse), B fallen or out of the workspace, or the tool slipping in the grasp by more than 5 cm or 30°. A 5° yaw
tolerance is reported as a stricter diagnostic. B is only ever moved by contact; nothing is teleported inside an
episode. Since v3 (2026-10-25) an unsafe impulse or a physics violation is never a success, even if the hold predicate is met later.

**Orientation goals (v3).** The task family also contains tumbles: `goal = flip:<axis>:<deg>` asks for a rotation about a body axis
(x or y) by ±90°, i.e. the object ends on an adjacent face (cube) or on its side (flat bar). The goal orientation is q_goal = q₀ ⊗ q(axis, Δ),
the error is the geodesic angle 2 arccos|⟨q_B, q_goal⟩| ≤ 10°, "tilt" is the angle between the body axis that should point up at the goal and
e_z (≤ 5°), the xy region is 12 cm (tumbling moves the centroid by about half an edge), and the "fell" gate drops its tilt condition. Objects
for this family: `cube_dc1` (8.7 × 8.7 × 8.1 cm, DexCanvas cube1 extents) and `bar_dc2` (15.1 × 5.2 × 2.7 cm); fixture `ledge` = the wall at
1.5 cm height (a pivot stop, not a barrier).

## 2. Teacher record and functional contact phases

### 2.1 Teacher record

A teacher record [`schemas.py: TeacherRecord`] is a time series (t_k, pose_k, twist_k) of the object plus contact
samples (contact id i, active flag, contact point p_i ∈ ℝ³ and outward object normal n_i in the object frame, force on
the object f_i if known, mode ∈ {stick, slide, off}, confidence, and a list of fields marked unknown). Two sources are
used:

* T1, real overhead video [`scripts/contact_redistribution/track_video.py`]: the top face of the object is tracked
  (colour segmentation or an anchored box tracked by CSRT with texture rotation), fingertips by the MediaPipe hand
  landmarker, metric scale from the hand model (±40 %). A fingertip is a contact when it lies inside the top-face
  footprint; its point is snapped to the nearest vertical face. Forces, contact heights on the faces and the palm
  underside are unobservable and flagged unknown.
* T0, synthetic multifinger reference [`teacher_import.py: synthetic_teacher`], labelled synthetic everywhere. A
  palm-up hand holds the object in the air; the yaw follows a smooth-step profile ψ(t); at each step the contact forces
  are the minimum-squeeze solution of the linear programme

      min Σ_i f_i·(−n_i)   s.t.  Σ_i f_i = −f_ext,  Σ_i p_i × f_i = −τ_ext,
                                 f_i·(−n_i) ≥ f_min,i,  f_i·t_i,k ≤ μ_i f_i·(−n_i)  (k = 1..8),

  with f_ext the gravity vector in the object frame, τ_ext = −I_zz ψ̈ e_z the inertial torque, and an 8-facet
  linearised Coulomb cone per contact. It is a physically consistent stand-in, not a recorded dexterous policy.

### 2.2 Phase segmentation and functions

[`phase_inference.py`] Phase boundaries are placed where the active-contact set changes or where |ω_z| crosses
0.15 rad/s; segments shorter than 0.15 s are merged. Each phase P_j carries an objective (type `yaw` with Δψ_j if
|Δψ_j| > 5°, otherwise `hold`), constrained DOFs (roll, pitch, and x, y if the object translated < 1 cm), and a set of
functions per contact with an evidence string and a confidence. The rules are explainable and not tuned per seed:

| function | evidence (object frame, phase mean) |
|---|---|
| support_weight | f_i,z / (m g) > 0.25 (force known) or the palm is under the object (video: assumed, confidence 0.4) |
| drive_rotation | rotating phase and sign(τ_i,z) = sign(Δψ_j) with τ_i,z = p_i,x f_i,y − p_i,y f_i,x (video: active fingertip, torque unknown, confidence 0.3) |
| resist_translation | f_i opposes the net force of the other contacts (cos < −0.1) while the object translates < 1 cm |
| stabilize_orientation | contact active while the object is at rest at the phase end |
| maintain_pivot | world position of the contact fixed within 5 mm during a rotation |
| permit_slip_release | contact released inside the phase, or in sliding mode |

Opposing contacts (n_a·n_b < −0.8) with both normal forces above 0.3 N are recorded as internal-force pairs. Nothing in
the later pipeline uses teacher fingertip positions as student targets, except the direct-contact baseline.

The set of required functions of a teacher is

    R = { f : f appears in a yaw phase } with weight r_f = max confidence,   plus support_weight,

[`planner.py: required_functions`].

## 3. Student contact sources and graphs

[`planner.py: student_sources, enumerate_graphs, agent_propose`] A contact source s has a kind (active or passive),
a fixed world normal for passive planar sources (table e_z, wall −e_y, corner wall −e_x), a friction coefficient, a
transmissible force bound (60 N for the jaw pad, 20 N for a tool, ∞ for passive sources, enforced by the 80 N gate)
and the set F(s) of functions it can provide:

    table:        {support_weight, resist_translation, resist_rotation, stabilize_orientation, maintain_pivot}   (the support edge is a pivot)
    wall, corner: {resist_translation, resist_rotation, maintain_pivot, stabilize_orientation}
    jaw / tool:   {drive_rotation, resist_translation, permit_slip_release}

A contact graph G = (S_G, a_G) is a subset S_G of sources containing the active source and the table, together with an
assignment a_G : R → S_G with f ∈ F(a_G(f)). The enumerator lists every passive subset and assigns each required
function to a capable source, preferring passive sources for resistive and supporting functions and the active source
for drive_rotation. The rule-based "agent" (no API) adds a rationale and, when the teacher resisted translation, maps
resist_translation and maintain_pivot to the wall. Graphs are candidates only; physics selects among them (§6).

## 4. Plan parameterisation and the state-conditioned reference controller

[`executor.py: PlanRunner, WaypointFollower`] A student plan is a sequence of K push phases (K = 2 for 90°, K = 3 for
180°, K = 1 or 2 for tumbles). Phase k has parameters

    θ_k = (face_k ∈ {0..5},  s_k ∈ [−0.9, 0.9],  h_k ∈ [0.15, 0.9] (top press: [0.05, 0.95]),  δ_k ∈ [−1, 1] rad,
           d_k ∈ [0, 0.16] m,  ψ_k ∈ [−π, π],  e_k ∈ [−0.3, 1.0] rad),

face = which body face of B is contacted (outward body normals ±e_x, ±e_y, ±e_z), s = lateral position along the face as
a fraction of its half-length, h = contact height as a fraction of the object's current height (side faces) or the position
across the top face (top press), δ = push direction relative to the inward face normal, d = push distance, ψ = yaw of the
effector about the vertical relative to the push direction (tools only; the jaw always pushes with its leading outer finger
face, ψ ≡ 0), e = elevation of the push direction (v3; searched only for orientation goals, 0 for yaw tasks). Phase k is
instantiated from the measured object pose (p_B, R_B) at the moment it starts (closed loop at phase boundaries). Since v3
the contact geometry is built in the **world** frame from the measured orientation, so the same parametrisation serves the
object upright and after a tumble: with n_w = R_B n_face, its horizontal part n_h, the tangent t = e_z × n_h and the box
half-extents along a world direction a(d) = Σ_i ½ dims_i |R_B^T d|_i,

    side face (|n_w,z| < 0.5):  c = p_B + n_h a(n_h) + t s_k a(t) + e_z (h_k − ½) · 2 a(e_z),
                                u = R_z(δ_k)(−n_h) rotated up by e_k   (u_z = sin e_k),
    top face  (n_w,z ≥ 0.5):    c = p_B + e_z a(e_z) + e_x s_k a(e_x) + e_y (2 h_k − 1) a(e_y),
                                u = sin e_k (cos δ_k, sin δ_k, 0) − cos e_k e_z     (press from above, tilted toward δ_k),
    bottom face (n_w,z ≤ −0.5): rejected for this phase.

For the yaw task (faces 0–3 while upright) this reduces to the original form
    contact point  c = p_B + R_B ( n_face · a_face + t_face · s_k · b_face + e_z (h_k − ½) H ),
    push direction u = R_z(δ_k) (−R_B n_face),  u_z = 0,
    TCP yaw        γ = atan2(u_x, −u_y) + ψ_k,   so that  y_tcp = u when ψ_k = 0,
    TCP position   p_tcp = c − x_tcp f_x − y_tcp f_y,   z_tcp = max(h_k H + z_off,  0.008 + z_tip),

where a_face, b_face are the half-lengths normal and tangential to the face, (f_x, f_y) is the functional point of the
effector in the TCP frame (0 for the jaw; the tool's functional centre for a tool, §7) and z_tip the lowest effector
point below the TCP. The lead ℓ, i.e. how far the effector extends beyond its functional point along u, is measured
from geometry: the leading finger face for the jaw, and for a tool

    ℓ(θ_k) = max { (v_xy − f_xy)·u_tcp : v ∈ V_tool,  0.003 < z_tcp − v_z < H − 0.003 },

the maximum over the tool's collision vertices V_tool (TCP frame) that lie inside the cuboid's height band at the
planned TCP height. Four waypoints are then appended: transit at the clearance height z_clear (10 cm for the jaw;
wall height + z_tip + 3 cm for a tool), pre-contact c − u(ℓ + 3 cm), push end c + u(d_k − ℓ) at speed v_k = 0.06 m/s,
and retreat. After the last phase the TCP retreats upward and idles so that the success predicate can hold. For a top
press the TCP approaches from above along −u and the lowest effector point (pad tip or tool tip) is placed on the face; a
side push with e_k ≠ 0 keeps its height until the touch point and rises only afterwards (otherwise the pad passes over
the object). Two v3 execution rules make pressing possible at all: (i) a push or press waypoint ends when the measured
robot–object contact force exceeds `robot.push_force_stop` = 40 N (a compliant push; the retreat follows), and
(ii) orientation goals use soft arm gains (`robot.compliant`: stiffness 1e3, damping 1e2 instead of 1e4 / 1e3). With
the default gains the arm loads about 40 N per millimetre of commanded penetration, so a vertical press passes the 80 N
gate within one control step; with the soft gains a slow press settles at about 7 N.

The waypoint follower is the shared reference controller u_ref(o): at every control step (20 Hz) the action is the
clipped, normalised pose error to the current waypoint on the bounded end-effector delta-pose interface (2 cm, 0.08
rad per step, jaw command fixed). Planner executions are therefore policy-compatible by construction and the same
controller serves the demonstration recorder and the residual-RL baseline.

### 4.1 Geometric screen

Before a phase is executed, its pre-contact, touch and end TCP poses are checked without physics: the gripper's
bounding box and all tool vertices, transformed to the world, must not intersect the wall boxes (inflated by 1 cm) and
the TCP must lie within 0.70 m horizontally of the arm base. A rejected phase is skipped and counted
(`infeasible_in_phase`), which the cost sees as an unrealised phase. This replaces the earlier behaviour where a tool
could be lowered onto the wall and levered out of the grasp (the cause of the tool failures in the first runs).

## 5. Optimisation: discrete proposals × continuous refinement with physics as the forward model

[`planner.py: CEMPlanner`] For each (method, graph) the plan parameters Θ = (θ_1..θ_K) are optimised by a
cross-entropy method whose forward model is the batched simulator itself (GPU PhysX on the workstation,
a process pool of CPU PhysX environments on the cluster, `sim_pool.py`). Faces are categorical with probabilities
π_k, continuous parameters are Gaussian with mean μ_k and standard deviation σ_k:

    sample N = 64 plans Θ^(i) ~ (π, μ, σ), clipped to the bounds; roll out each on its own start seed;
    c_i = C(m_i),  E = the 8 lowest-cost samples,
    π_k ← ½ π_k + ½ hist(face_k | E),   μ_k ← 0.3 μ_k + 0.7 mean(θ_k | E),   σ_k ← max(0.3 σ_k + 0.7 std(θ_k | E), σ_min),

for 6 iterations with the incumbent kept in the population (384 rollouts per method and graph; `--iters 12` is the
budget-matched 2× setting). The initial distribution is uniform over faces, μ = (s 0, h 0.5, δ 0, d 8 cm, ψ 0) with
σ = (0.5, 0.2, 0.6, 0.05, 1.8). The functional method adds one prior derived from geometry, not a script: when the
graph assigns a function to the wall, the first face distribution is tilted toward faces whose outward normal points
away from the wall, π_1(face) ∝ 0.7 softmax(−3 (R_B n_face)·(−n_wall)) + 0.3 uniform, i.e. the first push tends to
bring B toward the passive resisting source.

**Multi-start scoring (`--starts S`, v3).** Every sample still costs one rollout on its own start; the 16 best of an
iteration are rolled out on S − 1 further starts (one extra batch per iteration) and ranked by the mean cost (elite
re-scoring). An earlier variant that split the population into N/S unique plans × S starts lost the search breadth and
dropped the 90° goal-only result from 0.88 to 0.00; it is not used.

### 5.2 Priors for the first push (v3)

Two further methods share the functional cost and differ only in where the initial distribution of the first phase comes from:

* **Teacher wrench (`functional_wrench`).** From the teacher record the strongest driving contact of a rotating phase
  (score = |f| · confidence · phase angle) is described relative to the phase's tipping direction t = axis × e_z: offset a
  along t (+1 = the edge toward which the top moves), lateral offset b, the horizontal angle of its mean world force to t,
  and the force elevation. A downward force (elevation < −30°) is a top press, otherwise a side push at the contact's height.
  The student maps this with its own goal (its tipping direction from the signed goal axis, or the wall direction for yaw):
  a press in the outer region (a > 0.4) is snapped to the edge (a rigid pad acts as a lever only there). The categorical
  puts 0.6 on that face; (s, h, δ, e) get the mapped means with σ = (0.25, 0.08, 0.8, 0.35).
* **Wrench screen (`wrench_informed`, no teacher).** [`wrench.py`] For the box, its mass and the goal, a quasi-static
  tip-onset screen enumerates contact families (side faces × height, top face × offset) and push directions inside the pad
  friction cone and computes the smallest push force that starts the tip about the far bottom edge, with the pivot reaction
  inside its cone (plain table) or against the ledge, under the effector constraint that a side push cannot rise faster than
  0.1 rad (the pad's contact strip extends upward from the TCP and leaves the edge). The cheapest feasible family seeds the
  first phase the same way. For every box tested the screen selects the far-edge top press (5 N for the cube, 4.5–5.5 N
  for the bar), the family the DexCanvas fingers use (3–5.5 N).
* **Task-informed (`task_informed`).** The functional cost with the required functions written from the goal alone
  (yaw: drive, resist translation, support; tumble: drive, maintain pivot, support), no teacher: the control for
  "demonstration-informed" versus "task-informed" graph proposals.

For irregular objects the categorical over faces becomes a categorical over surface **patches** (`scripts/dexcanvas/contact_atlas.py`):
4,000 surface samples with normals are clustered into 24 patches, classified in the resting pose as side-pushable, top-pressable or
unusable, and the same screen runs per patch with the tipping edge taken from the support polygon. No simulator runs on these meshes yet.

### 5.1 Cost

All methods share the goal terms, measured at the end of the rollout:

    C_goal(m) = |Δψ_err| / 90° + 3 ‖Δp_xy‖ + 2 tilt / 45° + 5 · fail + 0.5 · (1 − success).

* Functional redistribution (proposed): C = C_goal + w_f U, where the unrealised-function term U counts, in the phase
  k* with the largest measured rotation, whether the sources the graph relies on were in fact in contact:
  U = [a_G assigns to wall] (1 − wall_contact_{k*}) + [wall ∉ S_G] max_k wall_contact_k + (1 − robot_contact_{k*}),
  with wall_contact_k and robot_contact_k measured contact flags (force > 0.5 N) during the push waypoint of phase k.
* Goal-only: C = C_goal, no teacher information, all graphs allowed.
* Trajectory-only: C = C_goal + w_t · mean_t | |ψ_err(t)| − ψ̂_err(t) | / Δψ*, where ψ̂_err is the teacher's remaining
  yaw error profile, time-normalised to the student rollout.
* Direct contact retargeting: the first phase's (face, s, h) are fixed at the teacher's torque-producing fingertip
  (the drive_rotation contact with the highest confidence, mapped to the student object); only δ, d are optimised.

## 6. Verification and reporting

The optimiser's own rollout is never counted as a result. The best plan of each (method, graph) is executed from 32
held-out start poses (seeds 100000+, position noise ±2 cm, yaw noise ±8°, a separate friction set in [0.4, 0.6]),
closed loop at phase boundaries, and the following are stored per start: success, strict success (≤ 5°), yaw error,
xy drift, tilt, fail reason (explosion, unsafe impulse, fell, tool dropped), wall used, number of contact transitions,
maximum robot and wall forces, physics violations, approach timeouts and screen rejections per phase. Methods are
compared on the held-out success rate with Wilson 95 % intervals; the graph of a method is the one with the lowest
optimiser cost (selected by physics, not by name).

**Evaluation protocol since v3 (important).** GPU PhysX results depend on the number of scenes in the batch: the bar
tumble plan scores 0.72 in the 32-env batch, 0.63 with 8 envs and 0.25 with 1 env on the same seeds, and the CPU PhysX
re-check of the clean tumble plans gives 0.00–0.06 for four of five settings (0.75 for the toward-the-robot press). The
edge press is a marginal contact whose outcome changes with the contact-solver configuration. Therefore: (i) planning and
held-out numbers are reported for the 32-env GPU batch the planner optimised in, (ii) every selected plan is re-verified on
32 CPU PhysX held-out starts (`scripts/dexcanvas/cpu_heldout.py`) and both numbers are shown side by side, (iii) replay
clips are recorded inside a 32-env GPU batch on the first held-out start the plan succeeded on
(`scripts/contact_redistribution/rerecord_videos.py`), never in a single-env scene, and the label states the backend and
the seed. A tumble counts as solved only when a plan passes both back-ends.

## 7. Tool mode

[`tools.py`, `scripts/contact_redistribution/select_tool.py`] YCB items are indexed from their collision meshes. For
each item the principal axis is the tool x axis; the handle is the end with the smaller cross-section; the grasp
section is 3 cm inside the handle end with the jaws closing across the thinnest local extent y_close
(z_tool = x_tool × y_close); the functional region is the far 3 cm. An item is graspable if its grasp thickness is
below the jaw opening minus 1 cm. Two proposers produce a shortlist of five under the same budget: a rule-based agent
(reach ≥ 12 cm, estimated mass < 0.4 kg, thin and wide-enough handle, elongation; rationale strings are stored) and a
non-agent heuristic (most elongated graspable items).

Every proposal is validated by a physics preflight: the open jaw is placed at the grasp frame (tool x → TCP x, closing
axis → TCP y, 12 mm above the pad tips), closed while the tool is held kinematically (preflight only, never in an
episode), released, settled under gravity, then moved ±5 cm in z and y and ±4 cm in x at 0.2 m/s. The tool is accepted
if both pads exert > 0.5 N, it slips < 1 cm and < 5° and stays above the table. The settled grasp T_tcp,tool, the joint
configuration and the effector offsets (functional centre (f_x, f_y) in the TCP frame, z_off, z_tip) are frozen in
`configs/contact_redistribution/preflight_<tool>.json` and used by §4; episodes start from this settled state. The
planner never reads tool names; it reads the validated effector frame and footprint.

## 8. DexCanvas teachers and what they showed (v3)

[`dexcanvas_import.py`] Dex-GEM/DexCanvas (HF) trajectories carry the object pose, 21 hand joints and per-frame contacts with
per-point object-frame positions and world normal forces (force on the object by the hand; verified consistent with the pose and
within 2.4 mm of the mesh). A trajectory becomes a TeacherRecord with one contact per finger (normal-force-weighted point, summed
force, outward mesh normal from the nearest face, stick/slide from the drift speed of the object-frame point, debounced) plus a
passive `table` contact whenever the lowest vertex is within 5 mm of the table. `infer_phases_general` segments on contact-set
changes and |ω| (any axis) and labels drive_rotation / resist_rotation (torque component along the phase axis), support_weight,
resist_translation, maintain_pivot, permit_slip_release, stabilize_orientation, with make/break events; `teacher_summary` then
yields the drive wrench of §5.2. The planner reads these records like any other teacher (`--teacher .../dexcanvas_<id>`).

What the data showed: the only table-top reorientations with large net rotation are cube tumbles in which the finger presses
**down** on the far top edge (force elevation −75° to −89°, 3–5.5 N) and then pushes the tilted edge forward; the 95° tumble is a
0.3 s flick whose quasi-static torque about the pivot has the wrong sign. Across 698 rotating phases of seven object classes a
phase rotates 10–15°, has three fingers in contact, one driver, half of its contact samples sliding, and is about the vertical in
only 6–29 % of cases. The discrete function label does not carry the pressing direction; the wrench does, and a rigid pad cannot
reproduce the human's direction (toward the centre, nearly vertical). The physics screen of §5.2 recovers the same contact family
with a direction the pad can execute.

## 9. Learning stage (gated, not run on the cluster)

Only after the model-based planner succeeds: at most 12 successful planner executions from distinct starts are
recorded on the policy interface (observation: privileged state, proprioception, goal, wall geometry, previous action;
action: bounded end-effector delta pose + jaw), with simulator snapshots every 5 steps for an intermediate-state reset
bank. A behaviour-cloning policy initialises PPO with a binary task reward, in the variants A (from scratch), B
(BC → PPO), C (uniform reset bank), D (success-guided bank, q_i ∝ ε + √(p_i(1 − p_i))). Results so far (workstation
GPU runs): BC replays fail (compounding error) and B reaches 0.00 held-out success at 1.5 M steps; the stage needs GPU
simulation and is paused on the cluster.

## 10. (W, V, M) constraint transfer (v4, 2026-10-25 afternoon) — what is implemented
Numbers in `RESULTS_WVM.md`; page https://claude.ai/artifact/9fa8YZJc8KcD8X68VL6i6e. This section replaces §5.2's "priors" as the transfer mechanism.

**Specification extracted per rotating phase** (`src/bdex/contact_redistribution/wvm.py`, `extract_wvm` from a teacher record and its phases,
`wvm_from_task` from the goal and geometry alone, `shuffle_wvm` for the mirrored control):
- W_demo (diagnostic only): onset / drive / release segments of the measured contact wrench about the instantaneous pivot (quantiles of
  τ_pivot, net-force direction cones, |f| quantiles, active-contact counts). Pivot = the box's lowest edge (ties toward the tipping direction)
  or the maintain-pivot contact.
- W_required: the task-relevant projection — τ_pivot ∈ [τ_min, τ_max] with τ_min = the gravity moment about the pivot at onset (zero for a yaw,
  where the table-friction moment is folded in), τ_max from I·α of the demonstrated twist (drive quantiles may be negative: gravity drives,
  fingers brake); a drift bound and an unwanted-force bound.
- V: allowed motion subspace {A v ≤ b, C v = d} fitted from the demonstrated twist, normalised per unit (fixed DoFs as equalities, rotation
  rate and drift as inequalities); axis, angle, pivot and tip direction attached.
- M: student requirements, not finger counts: required support modes (pivot sticks through the drive), ≥ 1 active driver, allowed make/break
  count, invariants; the teacher's finger schedule is kept as a diagnostic.
- Teacher → student adaptation (`plan_and_rollout.py: adapt`): the main rotating phase first; τ_min recomputed from the *student's* gravity moment,
  τ_max = τ_min × the teacher's dynamic headroom ratio (clipped 1–4), drift bound scaled by object size, V axis/tip/angle from the student's
  goal, M as extracted. Without this the teacher's numbers are in the teacher's scale and the screen points at the wrong contact family.

**Candidate contacts** (`contacts.py`): c = (p_obj, n_obj, T_obj, a_contact). `ContactAtlas.from_box` (6 faces × 5 × 9 = 270, bidirectional
with the planner's (face, s, h)) and `from_mesh` (surface samples → k-means patches with normals; patches are addressed by the planner and the
executor as face ids ≥ 6). Pushable = horizontal normal (push) or upward normal (press); never from below.

**LP relaxation** (`feasibility.py: screen_phase`): per candidate, a wide active friction cone (μ_pad 3.0 — the executor realises the direction),
passive unilateral contacts (table / pivot edge / wall / ledge) with 8-facet cones, force balance with gravity, moment about the pivot along
the axis = τ_min (contacts only; W_required already excludes gravity), **passive contacts may only resist the demanded rotation**, table
tangential forces excluded from a yaw's moment row, a pad-drag coupling for side pushes during a tumble (the rising edge drags the pad down,
μ ≈ 1.25). Output: feasible / minimum force F / margin; `false_rejection` reports the fraction of known successful plans rejected (0 / 4 on
every case). The LP is a relaxation: it cannot rank candidates of a round body about z and it accepts some pushes physics rejects.

**Planner arms** (`planner.py`, methods `wvm_{teacher,task,shuffled}_{V,VM,WVM}`): V adds a drift cost beyond the bound (for yaw goals the
bound is ≥ 6 cm — a pushed box drifts; an airborne teacher's zero drift removes every working plan); VM adds the drive-contact requirement and
the transition limit; WVM additionally seeds the first push from the top-8 LP candidates (location from the LP, direction from V) and adds a
soft force bound. The per-rollout success log gives exact rollouts-to-first-success.

**Protocol**: CPU PhysX pool for planning and held-out (primary; 7 min per 8-arm tumble job on 12 workers vs 32 min on a 32-env GPU batch),
GPU batch as the second solver (`_p2cg`), 32 held-out starts, Wilson intervals, Fisher tests on seeds-with-a-planning-success, perturbation
robustness (`perturb_check.py`: contact ±2 mm, friction ±0.1, solver iterations ×2). Two executor rules fixed in this stage: the 40 N force
stop applies to orientation goals only (it made wall-yaw plans brittle: goal-only 0.12 with it vs 0.91 without); the drift bound as above.

**Demonstration clips** (`demo_video.py`): left = DexCanvas kinematic replay in SAPIEN (MANO URDF, per-finger contact points and measured
forces, support edge), right = the student's plan on a held-out start with the simulator's contact point and force; camera opposite the
teacher's hand; phase-aligned (loading / drive / release ↔ approach / push / retreat); the student env receives the run's goal; single-env
replays reset with an integer seed; "plan done" = no waypoint left (the executor's `finished` flag flips when the last phase is queued).

**Findings (ten tumble seeds, five yaw seeds, three 180° and cylinder seeds)**: H1 holds on the tumble (LP-seeded arms 10/10 and 7/10 seeds
vs 0/10 for every arm without the candidate prior); H2 consistent but not significant (teacher 10/10 vs task 7/10, p = 0.11; held-out 0.18
vs 0.08); on the yaw the constraints are neutral (V) or harmful (M, W); 180° solved only by goal-only at K = 4, 64 × 12; cylinder unsolved.
Teacher rule adopted 21:00: only non-prehensile table-top demonstrations (pushing, pivoting, reorienting) serve as teachers; a same-object
control (`cube_dc2`, the teacher's own 5.2 cm cube) runs next to the cross-size result.

### 10.1 Additions of 2026-10-26 (night session)
- `--wvm-prior {top, families, robust}` in `plan_and_rollout.py`: `families` seeds the first population with the best two LP candidates per
  (kind, face) family; `robust` re-ranks LP-feasible candidates by feasibility under 16 sampled perturbations (object pose ±3 mm, friction ±0.1,
  mass ±10 %, required moment ±10 %, contact ±3 mm) with an effector-footprint-inside-face proxy. Measured: `families` does not change the
  strategy family; `robust` is worse than `top` on the tumble (E1, 0.09 vs 0.18) because the far-edge press needs the edge.
- `perturb_check.py --compliance`: adds arm-stiffness ×0.5 / ×0.25 conditions; softer gains make the press fail on every start.
- `process_figures.py` (candidate atlas with the LP verdict, chosen contact, pivot edge, fixture; mesh atlases), `pipeline_figure.py`,
  `compose_grid.py` (teacher left, student grid right), timeline figure in `demo_video.py`, `--phase` teacher-phase selector, grasped-tool
  contacts and camera, `e1_compare.py`, `e3_summary.py`.
- Page: `REPORT.md` is the authoritative report; `build_report_page.py` generates `results/wvm_site/index.html` from it (CLAUDE.md standard).
- Protocol lesson: plan and evaluate at the same horizon (E3); re-scoring 200-step plans at 320 steps favours slow constrained plans.

### 10.2 Additions of 2026-10-26 (morning): fixtures that are actually used
- **Measured fixture use.** `demo_video.py` reads the CPU contact list every frame and draws object–fixture contacts (wall, corner wall,
  ledge, stop) as green arrows with |impulse| × sim_freq, and writes `<clip>.json` with the peak fixture force and the number of frames in
  contact. A frame scan (arrow colour) found that several earlier "fixture" clips never touch the fixture (demonstration-derived wall turn,
  corner turn, 180° turn, knife, ledge tumble, corner tumble). Captions now state measured fixture use.
- **Scene variants.** `--config <yaml>` (sets `BDEX_CONFIG`, inherited by the pool workers and read back by `demo_video.py` from
  `plans.json`). `configs/contact_redistribution/cube_stop.yaml`: a 5 mm × 5 mm stop 4.5 mm beyond the cube's +y face (variant `ledge` with
  `ledge_thickness`), start noise per axis `[0.02, 0.003]`.
- **M: fixture requirement.** `--require-fixture`: the main rotating phase must show measured fixture contact (> 0.5 N), cost
  `w_m (1 − wall[k_rot])` at the VM / WVM levels. It encodes "the pivot function is redistributed to a fixture" as a contact-mode requirement.
- **Mixture prior.** `--wvm-prior mixture`: each LP-feasible (kind, face) family keeps its own Gaussian over (s, h, delta, dist, elev)
  (press: direction toward V's tip, elevation 0.5; push: along the face normal, elevation 0.25), updated from that family's elites. The
  earlier `families` prior shares one Gaussian across families, so a side push was sampled with a press's height and a 57° direction; this is
  why `families` never changed the strategy family.
- **LP rising push.** `--lp-rising-push`: side pushes may rise with the face (the executor's elevation > 0), so the pad does not drag the
  object down; the drag coupling measured for flat pushes is dropped for them and the candidate elevation may reach 1 rad. Without it every
  push on the face opposite the tipping direction is LP-infeasible; with it that family is feasible (45 candidates on the stop scene).
- Direct check of the stop mechanism (`stop_sweep2`, face 3 push, 3 starts): pushes at 55–75 % height, 13–15 cm long, rising 0.15–0.4 rad
  tip the 8.7 cm cube against the stop on all three starts (stop force 6–14 N); flat or short pushes do not.


## 11. Geometry-general contact transfer (GCT, 2026-10-26/27) — what is implemented

Why: the planner of §3–§10 parameterised contacts as (face, s, h) on a box, bound push directions to the six face normals, took the pivot from
bounding-box edges, allowed one straight push per phase with a fixed phase count, and recorded contact modes only as robot/wall/corner flags.
GCT removes all six assumptions; the same code plans for a cube, a cylinder, a concave bowl (48 coacd parts) and a sphere. Code: `src/bdex/gct/`
(`objects, motion, reference, effectors, env, controller, planner, students`), scripts `scripts/gct/` (`plan, render_result, render_pending, grid,
summarize, method_figures, summary_figure, ablation_figure, redistribution_figure, track_ball, ball_overlay, extract_teachers, build_page.sh`).

**Teacher reference (V, M, W).** Object pose trajectory V (DexCanvas: dataset poses, table at z = 0; video: tracked rotation, palm mapped to the table),
per-frame mode signature M = (support state airborne/stick/slide/pivot-roll from hull-point velocities, manipulator contact on/off, rotation class
still/vertical/horizontal), manipulator wrench W about the COM (DexCanvas: measured finger normal forces; video: gravity-free Newton–Euler [m a, I α]).
Retargeting into the student's world: yaw θ about the vertical through the start, start position chosen to centre the swept path in reach.

**Module 1 — contact representation.** Atlas A(O) = 96 k-means patches of an area-uniform surface sample, c_i = (p_i, n_i, T_i), normals oriented into
free space with the convex parts; during search the contact moves continuously, p_c = ProjectSurface(p_i + u t1 + v t2). Effector atlas in the TCP frame:
closed-jaw tip and side faces (soft-finger contacts, 1.5 cm torsional patch), antipodal grasp pairs found by ray casting through the object (works for
thin walls), box faces of mounted tools (spatula, hook, rod as fixed URDF links on the TCP; point contacts); body points (≤ 1–2 cm spacing) for collision checks.

**Module 2 — state-dependent feasibility.** Keyframes uniform in motion progress (1 cm, 6° or 0.4 s per unit, ≤ 60). Per keyframe: environment contacts
recomputed from the hull at the reference pose (≤ 4 mm from table or fixture faces), each classified from the reference velocity (separating: no force;
sliding: friction-cone edge opposite the slip; sticking: pyramid). LP per candidate (push pyramid + soft-finger torsion; grasp = two pads): residual of the
Newton–Euler wrench (units of the object's weight × 4), a force cap, and a **drive condition** (if the object could rest without the robot but the
reference moves, the robot wrench must do positive work along the reference twist). Static LP without the robot = where contact switches are allowed.
Reach and effector-body collision (table, fixtures, object) per keyframe. Optional W term: match the teacher's manipulator wrench.

**Module 3 — contact sequence.** Viterbi over keyframes, states {none, push(patch, face), grasp(pair)}, switch cost + static-equilibrium cost at a switch;
top-B diverse sequences by penalising used patches, plus push-only and grasp-only variants; `--min-seg` merges segments shorter than a duration into a
neighbour (a contact change costs a re-approach).

**Module 4 — CEM and execution.** Parameters per segment: (u, v), push tilt (a, b), depth or target force, wrist roll, TCP rotation-follow β; global time
scale, look-ahead, feedback gain; categorical over sequences. Contact-anchored tracking (`controller.py`): the effector face sits at X_ref(τ + look-ahead)·c
pressed along d = R(−n + a t1 + b t2); grasps follow X_ref·T_obj_tcp; each segment re-anchors on the measured pose and hands back to the absolute
reference by its end; the reference clock pauses during re-approaches and slows when the object lags. Execution variants: fixed depth, force-regulated
(`--force-ctl`, integrator on penetration), contact recovery (`--recover`, restart a segment from the current τ when the object is lost), long budget
(`--long-budget`, 3× the time-scaled reference — the original 1.6× cut off lagging rollouts). Robust final selection: the 6 best samples re-evaluated on 4
noisy starts, best mean.

**Non-prehensile support (2026-10-27, user request).** `--no-grasp`; `--fixture-fit` places walls at the extreme of the reference's swept volume and picks
the yaw (of 24) whose walls touch the object in most frames that need support (off the table or tipped > 10°); `--project` shifts those frames along the
wall normal onto the wall; `--project-table` lowers lifted frames onto the table; `--inplace` keeps the teacher's orientation profile while pivoting about
the lowest point (no lift, no relocation); `--max-cost` adds the largest DTW error to the cost so brief excursions (the bowl tilt) are not skipped.

**Evaluation.** Every plan is scored against the teacher's retargeted trajectory, never against its own projected reference: DTW-aligned pose error
(mean, largest, final), success = mean ≤ 3 cm and 20°, final ≤ 3 cm and 15°, no explosion/fall/force > 80 N; **strict success** = also largest error
≤ 5 cm and 30°; M agreement on aligned frames; W cosine of force and torque (teacher hand vs student robot + fixtures). 12 held-out starts (±1 cm, ±5°).
Information ablation arms: goal only (straight interpolation of start and final pose), V, V + M, V + M + W.
