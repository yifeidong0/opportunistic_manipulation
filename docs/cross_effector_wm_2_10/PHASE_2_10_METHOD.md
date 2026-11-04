# Phase 2.10 method

Updated 2026-11-04 05:20 CET. Describes what is implemented and, below, exactly what was frozen (`FROZEN_210.json`, 2026-11-04 01:54). Simulation only.

## Pipeline

**Goal-free, geometry-aware play → labelled contact-effect records → shared world model (WM) + outcome model (OM) → goal-conditioned primitive MPC → closed-loop execution.** One set of models and one primitive interface serves all three task families; the goal enters only the score.

### Scene, robot, observation

- xArm7 with a parallel-jaw gripper holding a rigid object as the tool (welded grasp from the hull, `envs/effector_library.py`); `pd_ee_delta_pose` at 10 Hz, ≤ 3 cm and ≤ 0.15 rad per tick; force reflex: tool backs off when the median of the last 3 ticks' simulated contact force exceeds 45 N; safety stop at 80 N for 5 ticks.
- Target object on a table with 0-2 passive boxes (wall, step, block, rail) from frozen recipes (`bench210/fixtures210.py`).
- Planner inputs: measured object pose and twist, tool (TCP) pose and twist, joint positions (for kinematic feasibility), object and tool convex hulls (point samples), fixture boxes, goal. Simulator-only quantities (contact impulses, modes) are used as training labels and for the force reflex/safety stop, never as model inputs. Real-robot route: object pose from perception, hulls from scans, force from the arm's joint torques; not implemented.

### Goal

`GoalSpec(p*, R*)` with masks; normalised error e = mask_R · geodesic(R, R*) + 600 deg/m · mask_p · |com_xy − p*| (5 cm ≙ 30 deg). Success gate: within 30 deg and/or 5 cm, supported, at rest, 3 ticks, after the first robot contact (`bench210/goals210.py`).

### Models

- **WM** (`models/wm28.py`, Phase 2.8 architecture): 7-member ensemble of geometry-conditioned MLPs over an interaction frame (origin at the object's centre of mass, x toward the nearest tool point, z up). Inputs: scalar state block plus five point sets (object surface, tool surface with fingers, nearest tool-object pairs, lowest object points, nearest object-fixture pairs for a masked set of boxes). Outputs per tick: rigid increment of the object, next twist, motion gate, contact activations, force proxy, TCP residual. Phase 2.10 adds an optional auxiliary head (`ev210`) for six multi-label object events of the next tick (slide, pivot, tip within 15 ticks, impact, settle, rest), labels from kinematics.
- **OM** (`models/pom28.py`, Phase 2.8 model `p`): whole-primitive outcome (end rotation, COM displacement, probability of motion, force) per proposal from the pre-contact pose, 5 members, reads the nearest fixture box only.

### Proposals and feasibility

24 scored contact primitives per decision from the Phase 2.8/2.9 generator (contact point on the hull, approach, post-contact direction/length/depth/speed, optional tool rotation, optional second leg, optional rotation-following arc about a hull pivot): 70 % rotation-following arcs and rising pushes for the required rotation, straight pushes along the required displacement when the goal has a position, the rest torque-ranked random samples. Every proposal is walked by the arm's inverse kinematics (`_kin_filter`). Options under test: twist-ranked samples, goal-geometry mix, fixture-sweep feasibility, CEM refinement, 48 proposals.

### Scoring and execution

Score = 0.25 · z(OM risk-averse expected error) + 0.75 · z(WM rollout reach-and-hold cost, risk-averse over members) + 0.3 · z(time), z = standardisation within the decision. The chosen primitive runs as a closed-loop intention (waypoints re-targeted from the measured pose every 2 ticks) until done, stalled, timeout or goal; then the planner decides again. Episodic memory repeats contacts that worked; retry re-runs, longer, a contact that gained ≥ 10 deg and fell back.

### Play (exploration arms, `play/play210.py`)

Each decision: ~30 proposals (coverage samples, the planner's own proposals for a random rotation or translation intention, fixture affordances), arm IK walk, 8 labelled by simulation from the saved state (counterfactuals, counted in the budget), continuation from one of them. Arms: A uniform; B WM-ensemble disagreement; C + novelty of predicted effect bins and contact-transition keys; D + transfer score from a cross-tool nearest-neighbour archive (`bench210/transfer210.py`) and retrieved archive contacts.

## Frozen controller (2026-11-04 01:54)

- World model **c5w** (`results/oplay210/wm/c5w`): Phase 2.8 `a` → c3 (3,000 steps on 4.58M ticks of Phase 2.8 + 2.9 play, 10 training tools, fixture sets up to 3 boxes) → c4 (+2,000 steps adding the Phase 2.10 play arms, 5.2M ticks) → c5w (+2,000 steps, support-change windows weighted 2×). Offline: combined error 0.951 at 30 ticks against 1.113 for `a`; tip onsets detected 66 % against 45 %.
- Outcome model Phase 2.8 `p` (25 %); world model 75 %; time 0.3.
- Proposals: twist-ranked geometric samples, goal-geometry arc share (full when the gravity direction must change, half for turns about the vertical, none without an orientation target), straight pushes for a position target, episodic memory and retry; inverse-kinematics filter; fixture sweep (tool body along the whole path outside every box by more than 3 mm).
- Not in the frozen controller (tested, not adopted): event auxiliary heads, risk-neutral or optimistic ensemble aggregation, hold at tolerance, rotation first, joint-goal max, CEM refinement, 48 proposals, faster primitives, the c4/c6w models.

## Novelty boundary

The pipeline shape (play → WM → proposal MPC) is not new (e.g. Dexterity from Supervised Play, Plan2Explore-style exploration, HACMan's object-centric contact actions). What this phase tests: one masked-goal interface across reorientation/reposition/repose with held tools and passive fixtures; matched-budget transfer of contact-effect experience across held tools; event-auxiliary dynamics judged by decision metrics.
