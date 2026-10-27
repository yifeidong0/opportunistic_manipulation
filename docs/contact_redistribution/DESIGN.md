> **Status 2026-10-27 08:45.** The GCT stage uses its own scene (`src/bdex/gct/env.py`, GCT-v0): any mesh object (cube2, cylinder1, bowl, ball),
> fixture boxes placed relative to the reference (walls, corner, 6 mm stop; `--fixture-fit` puts walls at the extreme of the swept path), the jaw,
> or a spatula / hook / rod mounted as a URDF link on the TCP; CPU PhysX, contact wrenches split into table / robot / fixture. The design below
> still describes `CubeContactTransfer-v0`.

> **Status 2026-10-25 21:10.** This design note describes the original yaw task (cuboid_01 / cuboid_02, one wall or a corner). Since then the
> config gained orientation goals (`--goal flip:<axis>:<deg>`, geodesic error, 0.12 m region), the objects `cube_dc1` (8.7 cm DexCanvas cube1),
> `cube_dc2` (5.2 cm cube2, the teacher's own object), `bar_dc2`, `cyl_dc1` (lying cylinder, mesh atlas), the `ledge` fixture, compliant arm gains
> for press goals and a force stop for orientation goals only. The transfer mechanism is now the (W, V, M) spec of `METHOD.md` §10. Everything
> below about the yaw task geometry, the success test and the physics gates still holds.

# Contact redistribution — design note

## Task (configs/contact_redistribution/cube_v0.yaml)
Cuboid upright on a table (ground plane at z = 0), one wall parallel to x at y = 0.17 m (variants: none, wall,
corner), xArm7 + UFACTORY gripper at (-0.56, 0, 0). Goal: +90° yaw relative to the start yaw, final xy inside a
0.08 m disc around the start, tilt ≤ 5°, still, no robot contact, held 0.5 s (strict diagnostic 5°). Cuboid edges
(0.12 × 0.10 and 0.15 × 0.095 m) exceed the measured usable jaw opening (0.089 m): no parallel-jaw grasp (Gate 1
checked it empirically: the closed jaw presses on the top face, 0 lift). Physics gates: explosion speed, max contact
force 80 N, depenetration-velocity cap, tool drop. Observation: privileged state (TCP, cuboid pose/twist, goal,
wall geometry, dims, friction, forces, previous action, tool fields). Action: bounded EE delta pose + jaw.

## Teacher
T0 synthetic multifinger record (`teacher_import.synthetic_teacher`): palm + thumb/index/middle, airborne in-hand
yaw, contact forces from a quasi-static LP (balance + linearized Coulomb cones + unilateral + minimum squeeze).
Labelled synthetic everywhere. T1 human-video importer (`human_video_record`) with calibration, keyframe
interpolation, unknown flags and overlay rendering; exercised on a synthetic stand-in clip because no real
overhead cuboid videos exist in the checkout (see AUDIT.md).

## Functional phases (`phase_inference.py`)
Phases from contact-set changes and rotation on/off; functions per contact from forces and motion:
support_weight, drive_rotation, resist_translation, stabilize_orientation, maintain_pivot, permit_slip_release;
internal-force pairs from opposing normals. Evidence strings and confidences are stored; nothing is tuned per seed.

## Student (`planner.py`, `executor.py`)
Contact sources: jaw pad (active) or a grasped YCB tool (active), table / wall / corner wall (passive, unilateral).
Graphs = active source + subsets of passive sources, with every required function assigned to a capable source
(enumerator) or with a rationale (rule-based agent, no API). Plans are K = 2 push phases, each parameterised by
face, lateral offset, height, direction, distance; waypoints are recomputed from the measured cuboid pose at the
start of each phase, executed by a batched waypoint follower on the policy action space (so planner demonstrations
are policy-compatible by construction). Continuous refinement: CEM (pop 64, 6 iterations, 8 elites) with batched
GPU physics rollouts as the forward model; the best sample's own rollout and 32 held-out starts are the verification.
Methods share primitives, budget and environment and differ only in cost/prior: functional (unrealized-function
penalty, prior toward the passive resisting source), goal-only, trajectory-only (teacher yaw profile tracking),
direct-contact (jaw at the teacher's torque-producing fingertip location).

## Learning (planned after Gate 3/4)
≤ 12 planner demonstrations from distinct starts → BC → PPO (sparse binary reward), ablations A–D of the plan
(from scratch, BC→PPO, uniform reset bank, success-guided reset bank), ported from the basketball-step PPO.
