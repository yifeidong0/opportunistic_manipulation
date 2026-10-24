# Method: functional contact redistribution for a jaw gripper, grasped tools and the environment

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
episode.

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

    table:        {support_weight, resist_translation, stabilize_orientation}
    wall, corner: {resist_translation, maintain_pivot, stabilize_orientation}
    jaw / tool:   {drive_rotation, resist_translation, permit_slip_release}

A contact graph G = (S_G, a_G) is a subset S_G of sources containing the active source and the table, together with an
assignment a_G : R → S_G with f ∈ F(a_G(f)). The enumerator lists every passive subset and assigns each required
function to a capable source, preferring passive sources for resistive and supporting functions and the active source
for drive_rotation. The rule-based "agent" (no API) adds a rationale and, when the teacher resisted translation, maps
resist_translation and maintain_pivot to the wall. Graphs are candidates only; physics selects among them (§6).

## 4. Plan parameterisation and the state-conditioned reference controller

[`executor.py: PlanRunner, WaypointFollower`] A student plan is a sequence of K push phases (K = 2 for 90°, K = 3 for
180°). Phase k has parameters

    θ_k = (face_k ∈ {0,1,2,3},  s_k ∈ [−0.9, 0.9],  h_k ∈ [0.15, 0.9],  δ_k ∈ [−1, 1] rad,  d_k ∈ [0, 0.16] m,  ψ_k ∈ [−π, π]),

face = which vertical face of B is contacted (outward object normals e_x, e_y, −e_x, −e_y), s = lateral position along
the face as a fraction of its half-length, h = contact height as a fraction of H, δ = push direction relative to the
inward face normal, d = push distance, ψ = yaw of the effector about the vertical relative to the push direction
(tools only; the jaw always pushes with its leading outer finger face, ψ ≡ 0). Phase k is instantiated from the
measured object pose (p_B, R_B) at the moment it starts (closed loop at phase boundaries):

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
and retreat. After the last phase the TCP retreats upward and idles so that the success predicate can hold.

The waypoint follower is the shared reference controller u_ref(o): at every control step (20 Hz) the action is the
clipped, normalised pose error to the current waypoint on the bounded end-effector delta-pose interface (2 cm, 0.08
rad per step, jaw command fixed). Planner executions are therefore policy-compatible by construction and the same
controller serves the demonstration recorder and the residual-RL baseline.

### 4.1 Geometric screen

Before a phase is executed, its pre-contact, touch and end TCP poses are checked without physics: the gripper's
bounding box and all tool vertices, transformed to the world, must not intersect the wall boxes (inflated by 1 cm) and
the TCP must lie within 0.66 m horizontally of the arm base. A rejected phase is skipped and counted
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
optimiser cost (selected by physics, not by name). Videos are CPU replays of the selected plan from the first
held-out start and show their own outcome.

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

## 8. Learning stage (gated, not run on the cluster)

Only after the model-based planner succeeds: at most 12 successful planner executions from distinct starts are
recorded on the policy interface (observation: privileged state, proprioception, goal, wall geometry, previous action;
action: bounded end-effector delta pose + jaw), with simulator snapshots every 5 steps for an intermediate-state reset
bank. A behaviour-cloning policy initialises PPO with a binary task reward, in the variants A (from scratch), B
(BC → PPO), C (uniform reset bank), D (success-guided bank, q_i ∝ ε + √(p_i(1 − p_i))). Results so far (workstation
GPU runs): BC replays fail (compounding error) and B reaches 0.00 held-out success at 1.5 M steps; the stage needs GPU
simulation and is paused on the cluster.
