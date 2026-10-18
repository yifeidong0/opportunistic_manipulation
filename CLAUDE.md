# CLAUDE.md — basketball-step branch (affordance-guided PPO mini test)

Orphan branch (no shared history). Spec: `experiments/basketball_step/README.md` (task, gates, deviations);
results: `docs/BASKETBALL_STEP_RESULTS.md`; reward equations: `experiments/basketball_step/reward_spec.md`.

## Environment
- conda env `bball` (clone of `opman` + torch 2.4.1+cu124 for ManiSkill GPU sim), ManiSkill 3.0.1 / SAPIEN 3.0.3.
  `opman` (CPU torch) still runs everything with `sim_backend="physx_cpu"` except rendering.
- Run with `PYTHONPATH=src` from the repo root, or `PYTHONPATH=../../src` from `experiments/basketball_step/`.
- Robot: xArm7 + UFACTORY xArm Gripper G1, agent `xarm7_bstep` (`src/bstep/robot.py`, subclass of the bdex port in
  `src/bdex/robots/`, URDF in `assets/robots/xarm7_xarm_gripper/`).

## Layout
- `src/bstep/env.py` BasketballStep-v0 (one scene, four conditions), `reward.py` shared reward/success functions.
- `assets/ycb_tools/` tool collision proxies + meta (built by `experiments/basketball_step/build_tool_assets.py`).
- `experiments/basketball_step/` preflights, gates, `train_ppo.py`, `eval.py`, configs, results.

## Running jobs (machine safety — mandatory)
31 GB RAM, 2 GB swap, 8 GB GPU. OOM previously crashed the desktop. Never start long or parallel jobs with `&`/`nohup`;
use `scripts/guard/launch.sh <name> <mem> --env bball -- cmd` or a job file for `scripts/guard/queue.py`.
At most 2 GPU training processes at once (check `nvidia-smi` headroom first). Logs: `results/logs/<name>.log`.

## Hard rules (task file)
- Ball and tool are moved only by contact; no teleports, welds, ramps, artificial forces in episodes. Reset places the
  robot and tool in the preflight-settled grasp state (documented), nothing else.
- Same success predicate, horizon, observation/action spaces, reward weights and eval seeds for all four conditions.
- PPO-from-scratch results are never overwritten by fallback (BC/RLPD) results.
