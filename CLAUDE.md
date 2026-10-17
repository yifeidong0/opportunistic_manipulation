# CLAUDE.md — borrowed-dexterity branch (sequential object-as-effector manipulation)

This is an orphan branch (no shared history with `ccom-dev`). Research plan: `docs/RESEARCH_PLAN_SEQUENTIAL_EFFECTORS.md`.
Decisions with evidence: `docs/decisions.md`. Results (numbers, paths, analysis, next steps): `docs/RESULTS.md`.

## Environment
- conda env `opman` (Python 3.11), ManiSkill 3.0.1 / SAPIEN 3.0.3, PhysX CPU. Run with `PYTHONPATH=src` (clear any other PYTHONPATH).
- Robot: xArm7 + UFACTORY xArm Gripper (G1), agent `xarm7_xarm_gripper` (`src/bdex/robots/`, assets in `assets/robots/xarm7_xarm_gripper/`, ported from ccom-dev).

## Layout
- `src/bdex/geometry.py` box geometry; `assets/tools.py` procedural tools + grasps; `envs/` scene + tasks;
  `affordances/candidates.py` joint tool/patch/grasp/contact/corridor generation and geometric screen;
  `execution/` IK executor, tool changer, stage rollout.
- `scripts/` experiments; `results/` outputs (git-ignored except small summaries).

## Hard rules
- Quaternions wxyz; `T_XY` = pose of Y in X.
- B is only ever moved by contact. No teleports of B, no joints, no progress-conditioned state changes.
- Selection code never reads tool names/families (`Tool.family`, `display_name` are for reports and the semantic baseline only).
- Success comes from measured B state (`envs/tasks.py: eval_*`), never from the chosen tool.
