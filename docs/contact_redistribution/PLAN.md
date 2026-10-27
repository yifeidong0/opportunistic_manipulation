> **Status 2026-10-27 08:45.** The geometry-general contact-transfer (GCT) stage (`METHOD.md` §11, `docs/gct/REPORT.md`) replaces the
> box-specific planner of this plan for new work: mesh contact atlas, state-dependent LP screen with a drive condition, Viterbi contact sequences,
> CEM with contact-anchored tracking; teachers DexCanvas 9611 / 82452 / 94789 and a human ball video; 11+ student embodiments per teacher; evaluation
> by similarity to the teacher's object trajectory. The learning stage (§9) stays gated off.

> **Status 2026-10-25 21:10.** This plan is the original brief (2026-10-23). What was built and measured since is in `METHOD.md` (§1–§9 the
> planner / executor / DexCanvas stage, **§10 the (W, V, M) constraint-transfer stage**), `RESULTS_WVM.md` (every number of the WVM stage, chronological),
> `RESULTS_DEXCANVAS.md` / `RESULTS_ZH.md` (earlier results, Chinese summary) and `HANDOFF.md` (status, queues, next steps). Deviations from the brief:
> the primary teacher became DexCanvas (measured forces); the task family gained orientation goals (tumbles), where the demonstration's contact
> family matters; the transfer object became an object-centric spec (W_required, V, M) with an LP relaxation over a contact atlas instead of
> function labels on contact graphs; the learning stage (§9) stays gated off. Standing rules from the user: teachers are non-prehensile table-top
> demonstrations only (no in-hand lifted turns); any cross-object comparison carries a same-object control; all jobs through `scripts/guard`.

# Borrowed Dexterity — Functional Contact Redistribution
## Claude Code implementation handoff and research abstract

**Status:** Proposed research implementation; not validated experimentally.  
**Target codebase:** Existing `borrowed-dexterity` branch of the Opportunistic Manipulation repository (`src/bdex/`).  
**First task:** Retarget TWO overhead human videos of reorienting DIFFERENT rectangular cuboids (not necessarily equal-sided cubes) to xArm7 + UFACTORY jaw gripper, using (A) jaw + walls/table and (B) agent-selected grasped YCB tool + walls/table. Estimate dimensions from calibrated video; visualize tracked contact flow.  
**Primary scientific question:** Can task-relevant physical functions of contacts in a dexterous-hand demonstration be redistributed across a simple gripper, tools, and environmental surfaces to produce a different yet feasible manipulation strategy?

---

# A. Instructions for Claude Code

## 1. Objective and scope

Implement a **minimal, falsifiable proof-of-concept** of *functional contact redistribution*. Two real overhead human videos of distinct rectangular cuboids (with simulated multifinger contact records as an optional debugging oracle, not a prerequisite) provides the cube's intended reorientation plus functional information about hand–object contacts. A student system must generate and physically execute a **different contact plan** with a simple gripper and fixed environment contacts.

The immediate target is each demonstrated rectangular cuboid initially upright on a table, reoriented to its video-specified target orientation (start with ~90° yaw when appropriate), remaining upright and stable upon release. Its edge length must exceed the gripper's usable jaw opening so whole-object parallel-jaw grasping is not possible. The gripper may push with pads/edges; the table provides gravity support; a wall or corner may provide unilateral reactions and pivot constraints. The student is **not** required to reproduce an airborne human in-hand trajectory: preserve task-level object outcome and relevant physical contact effects, not human wrist/joint kinematics.

**Do not** claim novelty or success before experiments. **Do not** write a hardcoded sequence `move to wall → press at face X → rotate by Y → release` as the proposed algorithm. Such an implementation may be used **only as an oracle feasibility baseline/data generator**, transparently labeled.

### Deliverables (in order)

1. Codebase audit and standalone design note identifying existing reusable modules and any task-specific assumptions.
2. Seeded ManiSkill task for cube planar reorientation with table/wall/corner variants, xArm7 and force/contact instrumentation.
3. Import BOTH human videos; calibrate scale, estimate each cuboid’s 3D dimensions with uncertainty, reconstruct object pose and hand–object contact-flow tracks, and export marked-up overlay videos. Keep simulated-teacher importer optional for debugging.
4. Functional contact-phase representation extracted from teacher contact records.
5. TWO student contact-graph families: (A) direct jaw + wall/table and (B) grasped YCB tool selected by an agent + wall/table. Optimize, execute and verify each; report feasibility separately.
6. Ablations vs goal-only planning, trajectory-only retargeting, and direct contact retargeting.
7. ONLY IF model-based optimization works: collect **at most 12 successful student trajectories total**, intentionally diversified across object initial poses (and, where feasible, both video cuboids); BC-warm-start PPO FIRST with a fixed effector (jaw + wall), THEN, only if successful, train an effector-conditioned policy for the same reorientation task. Adapt applicable AlphaNIST reset and PPO tricks without increasing demo count.
8. README, runnable commands, regression tests, rollout videos and honest results (including failures).

## 2. Repository integration constraints

Inspect the actual checkout before modifying it. The following names are **known from prior design notes, not verified against the live checkout**:

- `src/bdex/robots/xarm7_gripper.py`: xArm7 + UFACTORY jaw gripper model.
- `src/bdex/envs/tasks.py`: existing ManiSkill tasks.
- `src/bdex/affordances/candidates.py`: geometric candidate generation and screening.
- `src/bdex/affordances/physics.py`: physical feasibility heuristics.
- `src/bdex/stages/`: `StageSpec` and oracle task specifications.
- `scripts/guard/`: resource-limited job launching.
- `results/`: evaluation artifacts and videos.

Create a dedicated package such as `src/bdex/contact_redistribution/` and an isolated environment definition rather than modifying all old task scripts. Preserve old results, tests and branches. Reuse generic assets: robot URDF/controller, ManiSkill harness, random seeds, geometry transforms, contact force/impulse telemetry, collision/IK utilities, trajectory and video logging. **Do not inherit** the `face/slot/under` catalog or task-specific rank keys as the new approach. Keep old code only as an explicitly identified baseline.

Start by writing `docs/contact_redistribution/AUDIT.md` mapping concrete current modules → `reuse`, `baseline-only`, `replace`, or `not applicable`; correct guessed paths when repo differs.

## 3. Task specification

**Environment:** ManiSkill / SAPIEN rigid-body physics. Stationary xArm7 base; UFACTORY parallel-jaw gripper. Flat supporting table. Single vertical wall for v0; optional two-wall corner as an evaluation variation. One rigid cuboid with labeled body frame and asymmetric top-face texture/marker for observable yaw. The robot must not grasp the full cube between its jaws.

**Task parameters (configuration, not hidden constants):** cube dimensions, mass, inertia, center of mass, friction coefficients for cube/table/wall/jaw, robot base pose, table height, wall offset and orientation, start cube pose, desired yaw, time horizon and contact force limits. Set realistic baseline values only after checking reachability/collision in the loaded robot. Begin with a cube width larger than the measured jaw opening; do not assume arbitrary robot reach.

**Task success:** final cube yaw error ≤ 10° (with a stricter 5° diagnostic), bounded x–y position error relative to permitted goal region, small roll/pitch and near-zero final object speed; retain the final state after a settling interval with no robot contact. Report yaw progress and contact errors even when full task fails. Avoid reward or evaluation based on a nominal contact-graph ID.

**Physics gates:** no pose teleportation during executed task; no unmodeled external forces; no interpenetrating geometry; contact forces and gripper motor limits reported; realistic wall and table forces obey unilateral contact and friction cones. Use position-control constraints responsibly; reject trajectories that succeed only due to huge collision impulses.

**Observation conditions:** v0 privileged ground-truth poses, velocities and actual simulator contacts. RGB(-D) and human video are subsequent perception extensions, not prerequisites for demonstrating contact redistribution.

## 4. Teacher demonstration and its limits

### Track T0 — simulated multifinger teacher (optional diagnostic)

Input a **successful** dexterous-hand rollout from simulation. If no teacher is available in this repository, implement a loader/schema and a minimal physically consistent synthetic contact reference first, clearly marked *synthetic*, without claiming a learned oracle. Prefer integrating a real simulated dexterous teacher as soon as possible.

Capture time-indexed:

- Object SE(3) pose/twist, mass/inertia, target pose.
- Hand/finger poses and fingertip/object contact points in **object-local coordinates**.
- Contact activation, object-side normal, normal/tangential forces or calibrated impulses, relative velocity, slip/stick classification where identifiable.
- Environment supports (palm, table or other) and contact onset/offset.
- Confidence/unknown flags for unreliable estimates.

Synchronize contact records and pose traces. Define frame conventions precisely (`world`, `object`, `teacher hand`, `student TCP`, `tool`). Never interpret raw PhysX impulse as Newtons without dividing by the correct simulation timestep/aggregation interval.

### Track T1 — TWO overhead human videos (PRIMARY input)

Use TWO separate overhead videos of the palm-up human reorienting DIFFERENT rectangular cuboids, with visible fingertips and as much of the contact interface as possible. Calibrate camera and metric scale using a ruler, fiducial, or another known reference in each video. Estimate length, width, and height for EACH cuboid from visible edges and multiview motion if possible; report uncertainty and ambiguity. Do not silently assume a cube or infer hidden dimensions exactly from one top-down frame. Estimate 2D/3D cube pose and annotate ~5–10 keyframes of fingertip contact region and phase; interpolate conservatively. Mark palm underside/occlusion and force magnitudes **unknown**. A monocular top-down view cannot uniquely recover 3D contact forces; do not hallucinate force measurements. For v1, manual annotations are acceptable and should be published/reproducible. Evaluate sensitivity to noisy contact times/locations.

**Baseline distinction:** if the human demonstration is airborne while student uses a table, report that the *task goal*, not the full object trajectory, is transferred.


## 4A. Required video-to-contact-flow outputs (both videos)

For **video_01** and **video_02**, deliver: original video, calibrated camera/scale metadata, cuboid dimension estimate `(L,W,H)` with uncertainty, time-indexed cuboid 6D pose (or observable subset + uncertainty), fingertip/palm contact observations in cuboid-local coordinates, contact activation intervals, and **rendered annotated MP4**. Overlay object edges/axes, per-finger contact points and colored contact-flow trajectories with timestamps and confidence; distinguish measured/annotated tracks from interpolation and occlusion. Also export machine-readable `contact_tracks.json`/CSV and diagnostic reprojection error. If metric size cannot be recovered, explicitly request a scale reference or proceed with labeled relative-scale experiments; do not fabricate centimeters. Compare tracking/annotation quality across the two cuboids.

## 4B. Dual student modes and YCB tool-agent protocol

Run each video/object against both modes, reporting a 2 × 2 matrix: `(video_01, jaw+environment)`, `(video_01, YCB-tool+environment)`, `(video_02, jaw+environment)`, `(video_02, YCB-tool+environment)`. For tool mode, index available YCB assets, their meshes, collision geometry, graspable patches and functional surfaces. An agent may rank/propose a short list of YCB items with explicit rationale (contact geometry, force direction, grasp stability, collision clearance). Validate proposals via deterministic geometry/contact checks and constrained optimization; if all fail, report failure. Include a non-agent exhaustive/heuristic shortlist baseline under equal evaluation budget. Do not use privileged human hand contact forces inferred from RGB as ground truth. Do not allow the agent to inject task-specific scripted trajectories.

## 5. Functional contact representation

Build teacher-independent `ContactPhase` records containing:

- Phase time interval, object initial/target states and a toleranced object-motion objective.
- Required net external wrench or a **set of compatible wrenches** where identifiable.
- Required contact functions: supporting weight, initiating rotation, resisting translation, stabilizing orientation, maintaining pivot, permitting slip/release.
- Support/sticking/sliding status and important constrained/allowed object DOFs.
- Confidence fields and unobserved/under-determined aspects.

Do not treat raw teacher fingertip positions as mandatory student target positions. Do not treat net wrench alone as sufficient: opposing finger forces can cancel while still producing crucial grasp/contact constraints. Explicitly keep **internal-force/force-closure roles**, contact mode, and constraints where supported by evidence.

Start with simple, explainable contact-function heuristics using simulator contact data and motion; log their evidence. Later learning may replace them. Never secretly author a custom contact-phase plan per test seed.

## 6. Student contact redistribution

### A. Contact sources and candidate graphs

From v0 evaluate TWO contact-source families: (A) direct jaw-pad/edge → cuboid + cuboid → table/wall/corner; (B) gripper → grasped YCB everyday tool → cuboid + cuboid/tool → table/wall/corner. Tool choice is agent-proposed and physics-validated, not a fixed hardcoded YCB item. Check gripper-to-tool grasp stability, reach, clearance, contact wrench feasibility and collisions.

Generate candidate contact **graphs/modes** and continuous contact placements from mesh faces/edges, allowed robot approach directions and interaction functions. Example candidate sets include `jaw + table`, `jaw + table + wall`, `jaw + table + corner`. These are permissible graph families, not scripted phase sequences. Contact graphs should permit adding/removing a passive reaction contact during a reorientation phase.

### B. Feasibility checks

For each candidate, check:

1. Candidate contact normal compatibility and no penetration.
2. Unilateral environmental forces (`f_n ≥ 0`) and Coulomb friction limits (`||f_t|| ≤ μ f_n`), including stick/slip constraints as appropriate.
3. Object quasi-static wrench balance (first version) and consistency with the phase-level desired motion/rotation; progress to full dynamics if quasi-static assumption fails.
4. Gripper contact-force limits, robot joint limits, IK/reachability, collision, workspace and wall/robot interference.
5. Transitions between contact modes and a viable contact-establish/retreat maneuver.

Represent wall/corner reactions as **passive** variables satisfying mechanics; they cannot exert arbitrary pulling forces. Do not grant virtual contact forces that are not realized by geometry.

### C. Optimization and validation

Start with a two-stage solver:

- **Discrete proposal:** small contact graph set and sampled candidate contact patches/approach configurations; optional agent suggests hypotheses but must not choose the validated outcome.
- **Continuous refinement:** short-horizon quasi-static contact-constrained optimization / sampling-based CEM, minimizing object goal error + contact constraint violation + robot feasibility and controls, with warm starts from coarse waypoints. Contact mode changes can be handled by a limited beam search over feasible graphs.

Use local continuous variables for object pose, robot/functional contact pose, contact forces and phase durations. Allow student trajectories/timing to differ from teacher. A strict full-trajectory imitation loss is likely to make airborne-to-table transfer infeasible.

**Crucial verification:** replay top-ranked trajectories using real simulated contact dynamics from randomized starts. Do not count optimizer feasibility alone as success. Store predicted vs measured object state/contact modes, constraint violations, gripper effort, collision forces and failure reason.

## 7. Where an agent/LLM fits

The agent may take `ContactPhase` summaries, scene geometry and available contact sources, and propose *candidate functional mappings* (e.g., `teacher palm support → table`, `teacher resisting fingertip → wall`, `teacher torque-producing finger → jaw pad`). It may also propose candidate graph templates.

It must not dictate the final trajectory, bypass physics checks, invent precise forces from video, or silently adjust a manually coded script after viewing evaluation failures. The physics/geometry planner validates or rejects every proposal. Compare `with-agent proposal` vs a non-LLM contact-graph enumerator under the same search budget; do not require a paid API for core regression tests.

## 8. Baselines and ablations (required)

Implement four comparable paths given the same demonstrations, physics, robot and planning budget:

1. **Goal-only planner:** only initial/goal cube poses; no teacher contacts.
2. **Object-trajectory-only:** reference object pose trajectory; no contact roles.
3. **Direct contact retargeting:** encourage preservation of teacher contact positions/phases, when kinematically possible; document mismatch failures.
4. **Functional contact redistribution (proposed):** contact functions + object effects, free contact-source/graph allocation.

Add ablations: no wall, wall-only without corner, no teacher contact-force information, no phase decomposition, no active graph changes, noisy contact locations. Where tools are later added, compare bare jaw vs tool vs environment vs tool+environment, with a held-out tool set.

**Primary metrics:** physical execution full-task success on held-out starts; planning success under a fixed compute budget; yaw and roll/pitch errors; object stability; contact-mode match to intended functions; unexpected contact impulses; feasibility rejection precision; planner time; number of contact transitions. Report confidence intervals with seed-level results and negative cases. If goal-only works as well, state clearly that contact-functional information has not yet shown value.

## 9. Gated learning stage: ≤12 optimized demonstrations → fixed-effector PPO → effector-conditioned PPO

**This is required ONLY AFTER the model-based contact-constrained optimizer has achieved verified reorientation in ManiSkill. Do not launch PPO if optimization fails.** After optimization works, collect a **small, diverse set of successful student demonstrations** and warm-start a PPO policy. Keep planner success and policy success as separate measured outcomes.

### 9.1 Collect optimizer-generated demonstrations

1. Run the **automated** contact-redistribution planner on randomized feasible cube poses, yaw goals, wall offsets, cube sizes and friction coefficients. Do not use a fixed hand-written wall-pivot trajectory as the primary data source. A manually scripted trajectory is allowed only as a clearly labeled feasibility oracle if automatic planning fails.
2. Save full student trajectories: observations, xArm7 states, policy-compatible actions, cube pose/velocity, contact graph/modes, forces/impulses, goal, success flags, reset state, simulator parameters, and optimization metadata. Validate every trajectory by actual physics rollout, not optimizer cost alone.
3. **Hard cap: no more than 12 successful optimizer-generated student trajectories TOTAL for warm-starting**, across all initial object poses and both video cuboids. Prefer 6–12 distinct initial poses; count every trajectory used for BC, including augmented/replanned variants if they are distinct executed demonstrations. No silent expansion of the dataset. Failed optimizer trials may be logged for analysis but not counted as successful BC demos. Split train/validation by initial configuration, not by adjacent frames.
4. Cache physically consistent simulator snapshots along demonstrations for **intermediate-state resets**, including near-contact, pivoting and near-goal states. Restore complete robot/object/contact-relevant state; let the simulator settle/check consistency, and reject unstable resets.

### 9.2 Fixed-effector BC → PPO FIRST; conditional PPO only after success

- Use the same observation/action interface for BC and PPO. Initially privileged state is acceptable: cube pose and twist, wall geometry, xArm7 proprioception, previous action, target yaw, and optional inferred contact graph. Do not feed future teacher actions or evaluation-only information to the deployed policy.
- First fit a **BC policy** to the optimizer's state-action demonstrations. Evaluate closed-loop rollouts from original starts; a low BC action loss is not evidence of successful execution.
- **Phase RL-1:** train BC from at most 12 successful demonstrations for ONE fixed effector: direct jaw gripper + table/wall (no tool switching, no effector conditioning). Initialize PPO actor from BC; initialize/fit critic appropriately, then train with GPU-vectorized ManiSkill rollouts. Gate progression on held-out full-task success, not mid-reset success.
- **Phase RL-2, only after RL-1 works:** train a **shared effector-conditioned policy for the SAME cuboid reorientation task**, conditioning on jaw-vs-grasped-YCB tool identity, geometry, grasp transform and functional contact affordance. Start with a small, validated tool set selected by the agent and verified by the planner. Keep the total BC demonstration budget ≤12; use online PPO rollouts for additional experience. Compare against separate fixed-effector policies and zero-shot held-out tools; do not claim generalization without evaluation.
- For both phases: Test both **direct PPO fine-tuning** and **residual PPO** around a state-conditioned reference controller: `u = u_ref(o, goal) + alpha * delta_u_pi(o, goal)`. A time-indexed demonstration replay is not a valid reference for perturbed states unless retargeted/replanned.
- Use a **binary full-task reward** as the primary condition: yaw error within a declared tolerance, cube upright and stable after release, no unsafe collision. Allow a small common action/velocity/torque regularizer. Compare separately with a dense progress/contact shaping ablation; do not make success depend on copying a prescribed contact sequence.
- Evaluate **from original task initial states**, not only cached mid-trajectory resets. Freeze independent held-out cube/wall/friction combinations before training. Report success, time, force/torque limits, contact failures, sample efficiency and learning curves over multiple seeds.

### 9.3 Adapt applicable techniques from AlphaNIST (arXiv:2610.13354)

Reference: **AlphaNIST: Emergent Assembly Skills from Binary Task Rewards** (2026), https://arxiv.org/abs/2610.13354 and https://arxiv.org/html/2610.13354v1 . It reports *from-scratch*, multi-task, sparse-reward PPO on NIST assembly tasks. **Our pipeline is different:** use planner demonstrations for warm-starting, then selectively adopt its exploration and training design. Do not claim AlphaNIST itself uses BC or demonstrations.

Applicable techniques to test:

1. **Diverse reset-state bank (high priority).** Use the physically validated optimizer snapshots to cover the complete task, including hard contact transitions. AlphaNIST's reset-bank idea is applicable even though our bank is initially demonstration-derived.
2. **Success-guided reset sampling (high priority after pilot).** Maintain a rolling success estimate `p_i` per reset entry or bucket and sample with `q_i ∝ epsilon + sqrt(p_i*(1-p_i))`, as in AlphaNIST. Preserve nonzero coverage of difficult and original initial states; compare with uniform reset sampling. Do not let mid-trajectory success dominate the reported full-task score.
3. **Sparse binary success objective (high priority).** Use a clear terminal success condition and small control regularization; compare against the previous dense affordance/trajectory reward. Avoid injecting the planner's entire strategy into reward shaping.
4. **GPU-parallel PPO (high priority).** Reuse the repo's ManiSkill PPO infrastructure. Scale conservatively with profiling (e.g. 64 → 256 → 1024 environments only if hardware allows). AlphaNIST uses Isaac Lab and very large distributed runs; its exact scale is **not** a sensible default for this repo. Start with a tested PPO configuration; log rollout throughput and memory.
5. **Shared policy across heterogeneous starts (later).** Train one geometry/goal-conditioned actor across cube and wall variants rather than separate per-configuration specialists. A point-cloud encoder is optional if privileged geometric state is sufficient for the toy experiment.
6. **Hardware-aligned controls (high priority).** Respect actual xArm7 joint-speed, torque, gripper and contact limits; do not copy AlphaNIST's Franka-specific limits or controller gains.

**Do not blindly copy:** AlphaNIST's 20-task training setup, 64K–256K environment counts, 25 Hz Franka control interface, 0.001 m assembly threshold, or its particular network hyperparameters. They are not validated for this cube-reorientation setting.

### 9.4 Minimum learning ablation matrix

| Variant | Initialization | Reset distribution | Reward | Purpose |
|---|---|---|---|---|
| A | Random PPO | Original starts | Binary | From-scratch reference |
| B | BC → PPO | Original starts | Binary | Value of optimizer demonstrations |
| C | BC → PPO | Uniform demonstration reset bank + original starts | Binary | Value of reset coverage |
| D | BC → PPO | Success-guided reset bank + original starts | Binary | AlphaNIST-inspired sampling |
| E (optional) | BC → residual PPO | Same bank as D | Binary | Value of residual control |
| F (optional) | Same as D | Same bank as D | Dense shaping | Sparse vs shaped reward |

Match online interaction budgets, initial-state evaluation, seeds, and simulator fidelity. Record the optimizer cost and demo count separately from RL interactions. If BC+PPO does not improve over BC or optimizer execution, report that explicitly.

### 9.5 Stop/go conditions and alternative

- **No successful optimized student trajectory:** fix physical feasibility, contact graph, optimizer or controller first. PPO is not a substitute for proving task feasibility.
- **BC cannot replay successful trajectories:** inspect observation/action mismatch, control latency, reset-state reconstruction and insufficient demonstration diversity before running large PPO.
- **PPO learns from intermediate resets but fails from original starts:** expand reset coverage, train on original starts and improve long-horizon stability; do not report mid-state success as task success.
- **On-policy PPO remains sample-inefficient:** optionally compare demonstration-based SAC/RLPD as a separately identified *off-policy* alternative; RLPD is not PPO.

## 10. Sim-to-real and scale-up

First establish reliable simulation mechanics. Next validate xArm7 contact forces and low-level compliance on hardware; use conservative speeds, bounded contact forces, emergency stop and padded test fixtures. A video of human demonstration does not by itself verify 3D contact mechanics.

After the cube proof-of-concept, scale in this order:

1. Cuboids of unseen dimensions, friction coefficients, wall positions/angles, and target reorientation goals.
2. Multiple teacher demonstrations with different contact-phase patterns; show the system does not merely memorize one graph.
3. Alternative environmental surfaces and corner configurations.
4. Grasped everyday/YCB tools as optional new contact sources, including **functional patch** and **grasp feasibility** search.
5. Separate tasks (thin-object flip, recessed rotation, constrained retrieval); use basketball-on-step as a difficult expansion only after feasibility checks.
6. Shared embodiment/contact-conditioned policy and evaluation of recovered dexterity gap vs multifinger teacher, bare jaw, and jaw+environment.

Do not conflate matching teacher final task outcome with matching in-hand trajectory; explicitly document what notion of transfer each experiment supports.

## 11. Suggested layout (adapt to actual repository)

```text
src/bdex/contact_redistribution/
    schemas.py                 # teacher contact record, contact phase, graph, student plan
    teacher_import.py          # sim contacts; human annotations
    phase_inference.py         # infer support/drive/stabilize functions
    graph_candidates.py        # gripper/environment/tool contact options
    geometry.py                # frame transforms, patch extraction, collision/IK interfaces
    feasibility.py             # unilateral/friction/robot/force constraints
    optimizer.py               # short-horizon graph-conditioned planning
    executor.py                # ManiSkill execute/measure/replan
    evaluation.py              # matched baselines and metrics
src/bdex/envs/cube_contact_transfer.py
scripts/contact_redistribution/
    inspect_teacher.py
    run_teacher_import.py
    validate_cube_env.py
    plan_and_rollout.py
    evaluate_baselines.py
    generate_student_demos.py
    train_student_rl.py       # mandatory BC -> PPO mini-test after planner success
configs/contact_redistribution/
    cube_v0.yaml
    evaluation.yaml
results/contact_redistribution/
docs/contact_redistribution/
    AUDIT.md
    DESIGN.md
    RESULTS.md
```

## 12. Immediate work order and stop/go gates

**Gate 0 — Audit:** confirm actual paths/API, robot grasp width, simulator contact units, feasible cube/table/wall layout. Deliver short written audit, no large refactor.

**Gate 1 — Task validity:** cube is genuinely too big for direct gripper grasp; contact telemetry and yaw/stability evaluator work; at least a controllable feasible contact-push configuration exists without teleportation.

**Gate 2 — Teacher data:** one simulator teacher trajectory with object path and contact-role information; uncertainty marked; separate importer for hand-annotated video.

**Gate 3 — Automatic redistribution:** planner generates at least one student plan **without preassigning** the desired wall-contact phase and executes it successfully in sim. If it cannot, classify failure as candidate generation, force balance, geometry/IK, optimizer or controller.

**Gate 4 — Scientific evidence:** matched goal-only and trajectory-only comparisons on held-out setups. If contact information gives no consistent value, redesign the benchmark/contact representation before building RL.

**Gate 5 — Learning:** collect ≤12 validated optimizer-generated demonstrations from distinct starting poses, run fixed-effector BC → warm-started PPO first; only after success run effector-conditioned PPO with AlphaNIST-inspired reset coverage/sampling ablations, and evaluate repeatability and transfer; include seed-level learning curves and independent held-out tests.

### Required engineering discipline

- Tests for transform/frame conversion, conservation/wrench calculation, force sign, friction feasibility, contact-state reconstruction and success verifier.
- Set seeds and save configuration, git revision, runtime, simulated contact traces and video for every reported rollout.
- Preserve negative outcomes and failed optimizer instances in the report; no tuning on the designated held-out evaluation set.
- Limit GPU/CPU parallelism and memory according to existing `scripts/guard/` protections; prior simulation jobs caused desktop OOM crashes.
- Keep this implementation as a research prototype with explicit assumptions, not a polished end-to-end VLA product.

---

# B. Research abstract (~300 words, English)

**Borrowed Dexterity: Functional Contact Redistribution from Dexterous Hands to Simple Grippers**

Dexterous robotic manipulation is often pursued through increasingly articulated hands capable of coordinating multiple active contacts. Yet the physical effects required by many manipulation tasks—support, rotation, stabilization, and constrained motion—need not be generated exclusively by independently actuated fingers. A simple gripper may obtain complementary capabilities by exploiting contact with surrounding surfaces or by grasping objects that temporarily serve as alternative end-effectors. This motivates a central question: can successful dexterous manipulation demonstrations be translated into physically different contact strategies that a simpler robot can execute?

We propose *Borrowed Dexterity*, a framework for functional contact redistribution across robot, tool, target object, and environment. Rather than imitating demonstrator joint trajectories or matching fingertip locations, the framework extracts task-relevant object motion, contact phases, wrench requirements, and stabilizing constraints from a multifingered-hand demonstration. A contact-graph planner then searches over available gripper surfaces, grasped objects, and environmental contacts, assigning active and passive contact roles according to geometry, friction, force transmission, and robot reachability. Physics-constrained optimization synthesizes executable motions that preserve the intended manipulation outcome while allowing different contact locations, timings, and intermediate object states. Successful student trajectories can subsequently initialize contact-conditioned policies, with reinforcement learning improving robustness under variations in object properties and environmental geometry.

Our initial testbed uses two overhead human videos reorienting differently sized rectangular cuboids. We estimate their geometry, visualize fingertip contact-flow trajectories, and synthesize alternative strategies for an xArm7 using either direct jaw contacts with walls and tables or an agent-selected grasped YCB object with environmental support. After model-based plans succeed, no more than twelve diverse optimized demonstrations initialize fixed-effector PPO; effector-conditioned PPO for the same task is attempted only after this baseline works. Controlled comparisons against goal-only planning, object-trajectory retargeting, and direct contact matching will assess whether functional contact information improves physical feasibility, transfer, and execution success. We further plan to investigate additional tools, novel environmental supports, and tasks involving large or otherwise ungraspable objects. The broader objective is to characterize when dexterity can be recovered not by increasing hand complexity, but by intelligently redistributing contact functions to physical resources already available in the world.

**Note:** This is a prospective abstract; no empirical improvement or transfer result is claimed yet.
