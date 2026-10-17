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

## Running jobs (machine safety — mandatory)
The workstation has 31 GB RAM and 2 GB swap. Unguarded parallel jobs and a CUDA JIT compile (gsplat: ~20 parallel `cicc`
at ~3 GB each) triggered the kernel OOM killer, which killed VS Code / Chrome first (oom_score_adj 300) and crashed the
desktop session three times on 2026-10-17/18 (`journalctl -b -1 -k | grep oom`).
- Never start long or parallel jobs with `&`, `nohup` or `setsid` directly. Use `scripts/guard/launch.sh <name> <mem> -- cmd`
  (systemd user unit in `bdex.slice`: per-job MemoryMax, OOMScoreAdjust=1000, survives session restarts) or a job file
  run by `scripts/guard/queue.py` (≤ N parallel, starts only while MemAvailable > 8 GB).
- `bdex.slice` (~/.config/systemd/user/bdex.slice): MemoryHigh 14G, MemoryMax 18G for all jobs together.
- CUDA extension builds (gsplat, torch extensions) only through the guard, alone, with MAX_JOBS=2 (set by launch.sh).
- Inspect: `systemctl --user list-units 'bdex-*'`, logs in `results/logs/<name>.log`; stop: `systemctl --user stop 'bdex-*'`.

## Hard rules
- Quaternions wxyz; `T_XY` = pose of Y in X.
- B is only ever moved by contact. No teleports of B, no joints, no progress-conditioned state changes.
- Selection code never reads tool names/families (`Tool.family`, `display_name` are for reports and the semantic baseline only).
- Success comes from measured B state (`envs/tasks.py: eval_*`), never from the chosen tool.
