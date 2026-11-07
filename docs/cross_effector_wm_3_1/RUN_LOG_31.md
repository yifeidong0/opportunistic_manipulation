# Phase 3.1 run log

t0 = 2026-11-08 00:19 CET; deadline = 2026-11-08 12:19 CET (12 h). Branch nov_5_contact_graph_2_13, commit 3d4e9c4. Executor: Claude (autonomous).

- 00:19 t0 recorded; inspection of branch, jobs, machine, code paths named in the plan.
- 00:27 physical_tool.py written (dynamic tool actor, nest, acquisition, contact accounting, frozen drive); smoke31.py.
- 00:30 marker transverse grasp: acquisition ok (4 approach ticks, 0.13 mm TCP error, both pads, gap 0.06), transport 5 stages retained (slip ≤ 0.2 mm), 2 N tip load no slip, open → tool fell (z 0.29 → 0.01). IK frame bug (base vs world) fixed before.
- 00:33 grasp geometry moved to grasps31/geometry.py (mesh slabs; sign bug fixed; dense surface samples; handle-end prior); spoon handle-end grasp (station 0.08) acquired but a 2 N load at the bowl (≈ 0.14 m arm) rotated the spoon out of the pinch — a real retention limit to be screened.
- 00:34 coacd: preprocess 'on' collapses both tools to 1 piece; 'auto' at threshold 0.04 gave spoon 2 / wrench 5 pieces; finer thresholds under test.
- 00:38 integrity sequence on the marker complete (acquire → transport → 2 N load → push the cube 11 cm with the tool → open → fall), per-tick video results/phase_3_1/smoke/040_large_marker_transverse_0.030_0.00_physical.mp4 (23.5 s). coacd: spoon 2 pieces, wrench 5 (threshold has no effect: cached result). Proposal funnel + screening runner written; test run: 3 axial picks failed acquisition (reason under check).
- 00:39 integrity audits: scene has exactly the 2 gripper loop-closure drives and the tool is a single PhysxRigidDynamicComponent (no joint / drive / attachment); state restore + identical 12 random actions: first replay within 0.36 mm / 6.5e-4 quat of the original (contact-solver warm start), second and third replays identical (0.0) — declared replay tolerance 1 mm over 12 ticks. Axial grasps unreachable at the nest with the handle pointing away from the robot → nest yaw now derived from the handle axis (handle toward the robot).
- 00:41 grasp screening launched for 3 tools (1,200 proposals → 48 physical screens each; axial family still failing at the approach, under diagnosis).
- 00:42 IK joint-limit check + restarts (axial grasps were reaching clamped solutions); PhysicalToolGeometry adapter written (tool surface in the TCP frame from the measured T_GT + bare-gripper finger geometry).
- 00:45 nest raised to 6 cm (rolled / axial approaches reach in 4-5 ticks; at 3 cm they diverged); screening v0 archived (IK bug) and relaunched for the 3 tools.
- 00:51 screening v1 (nest 6 cm, IK limits): marker 13/48 acquired, 10 stable (5 transverse / 3 axial / 2 reversed); spoon 13 acquired, 8 stable; wrench 17 acquired, 10 stable. Failures: 'approach' 15–17 (unreachable orientations: rolled axial, grasps whose approach axis points up from below the table), 'ik_pregrasp' 13–14, no two-finger contact 2–5. Added the approach-direction screen (approach axis must not point upward); screening v2 launched (v1 archived).
- 00:51 play31 (physical play collector) tested: 1 scene, marker × foam brick, acquisition 1/1, 3 decisions, 24 labelled branches, 1 drop, 1,008 ticks in 17 s wall.
