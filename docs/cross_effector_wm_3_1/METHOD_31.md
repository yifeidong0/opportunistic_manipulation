# Phase 3.1 method — physically grasped tools (living document; updated hourly)

## Physical tool mode (`src/opportunistic_play/envs/physical_tool.py`, env id `OPlayPhysTool-v0`)
- Bare xArm7 + UFACTORY gripper agent (`xarm7_cr`: mimic PD on the two outer knuckles, 4 N·m knuckle force limit, pad friction 2.0, 15 mm torsional patch radius — repository settings, not newly measured); the tool is an independent dynamic actor built from the YCB mesh in its own body frame (no TCP mount transform): convex hull for the rod-like tool, convex decomposition (coacd) for concave tools, mass = effector-library density-derived estimate (labelled), inertia from the hull scaled to that mass, tool material μ = 0.6, PhysX default friction combine.
- Physics unchanged: 500 Hz / 10 Hz control, solver 15 position iterations.
- Nest: kinematic pedestal (3 × 1.5 × 3 cm) at world (−0.14, 0.30) under the tool's centre of mass, the tool resting on it with its long axis along world x.
- Acquisition (`acquire(T_GT_requested)`): T_WG = T_WT · T_GT⁻¹; pregrasp = T_WG backed off 6 cm along the approach axis, set by IK as a reset-time arm write with the gripper open (supported pregrasp initializer; reported); the TCP is servoed to T_WG with the delta-pose controller (2 cm / 0.08 rad per tick, closed loop on the measured TCP pose, tolerance 3 mm / 3°); the fingers close by drive target (+1 → 0.85 rad) for 1.5 s; the TCP lifts 8 cm (10 ticks) and settles 1 s. From closure on, the jaw command stays +1 and there are no pose/qpos writes (the env's `step` owns the jaw channel; `set_arm` asserts the gripper is open).
- Recorded: T_GT_requested, T_GT_after_close, T_GT_after_lift, finger links in contact, gap proxy, slip between close and lift, support contacts; success = both pads on the tool, no table/nest contact, tool lifted ≥ 2 cm above the nest.
- Contacts: every contact involving the tool is classified finger / hand / cube / table / nest / fixture with the substep impulse; per control step the impulses of tool- and cube-involving pairs are accumulated over all 50 substeps (`F_mean = ΣJ / control_dt`) and the peak substep force is kept (`F_peak`). The cube's contacts through the tool are reported as `robot` contacts (link `tool`) for the existing pipelines; direct finger–cube contacts keep their finger link name.
- Frozen attachment (ablation only): `freeze_tool()` creates a SAPIEN drive between the `tcp` link and the tool at the realized T_GT with all six relative DoF limited to zero and stiff drives — a declared constraint, not a contact. Fingers keep their closing command.
- Diagnostic loads: `apply_tool_force` (force mode, at a world point) — screening only, never in manipulation rollouts.

## Grasp geometry (`src/opportunistic_play/grasps31/geometry.py`)
Principal axis of the dense surface samples of the collision mesh; the handle end = the thinner half (mean cross-section width per side) — a geometric category prior (no names). A station s (m from the centroid toward the handle end) gives a slab centre and cross-section; families: transverse (axis across the pads, approach from above, roll about the axis, slab centre 12 mm inside the pads) and axial (axis along the approach, handle `depth` inside the pads, roll about the axis). T_GT = T_TG⁻¹.

## Status of the integrity gate (section 4.3 of the plan)
See RESULTS_31.md / RUN_LOG_31.md.
