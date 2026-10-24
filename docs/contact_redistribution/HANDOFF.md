# Handoff — contact redistribution (branch `contact-redistribution`), 2026-10-24 13:30 CEST

Continue on the local PC (RTX 3080, GPU PhysX). This note replaces the 2026-10-23 handoff. Chinese summary of all
results: `RESULTS_ZH.md`. Method with the math: `METHOD.md`. Results page: `scripts/contact_redistribution/build_page.py`
→ `results/contact_redistribution/page/index.html` → https://claude.ai/artifact/RudUPfmNgajjzfmUYr7F18 (version 3,
published 2026-10-24; republish from that same file path with the `media/` files).

## What happened on the cluster (2026-10-24)
- The Arrhenius cluster cannot run SAPIEN on any GPU (GH200 nodes are aarch64, the login-node L40 is in prohibited
  compute mode, fat/cpu partitions reject the account). Everything ran on the login node CPU through a new
  process-pool forward model (`src/bdex/contact_redistribution/sim_pool.py: PoolSim`, 16 CPU PhysX envs, one
  200-step rollout ≈ 1 s per env). The GPU path is unchanged (`BatchedSim`); `plan_and_rollout.py --backend cuda`
  (default) uses it. On the PC use `--backend cuda` as before.
- **Tool mode diagnosed and fixed** (`executor.py`, all three causes were geometric, see METHOD.md §4.1 and the page §6):
  tool yaw ψ per phase (projected onto the nearest of 12 feasible candidates), lead from the tool vertices inside the
  cuboid height band, transit height clears the wall with the tool tip, geometric screen (wall boxes + measured
  0.70 m reach) for tools only. The jaw path is unchanged from v1 (physics is the arbiter), so v1 jaw numbers stand.
  v1 GPU results are archived in `results/contact_redistribution/plans_gpu_workstation/`; new runs go to
  `results/contact_redistribution/plans/` (the aggregator reads both and tags them v1 / v2).
- First v2 result, cuboid_01 + spatula (CPU, full budget): functional 0.00 held-out but median yaw error 29.8° with
  the tool+table+wall graph (v1: ~80°); goal-only 0.00 / 71°. The CPU replay of the functional plan ends at 3.6°
  yaw error but drifts out of the 8 cm region. Tool mode now rotates the cuboid; it does not yet succeed.
- Regenerated (git-ignored on the workstation, now force-added): teacher records for both real videos and the
  synthetic teachers, plus 180° synthetic teachers `teacher/synthetic_cuboid_0{1,2}_180`.
- New scripts: `trace_plan.py` (per-step trace of the selected plans → contact-timeline figures on the page),
  `refresh_page.sh` (trace missing runs, aggregate, rebuild), `jobs/cr_cluster_queue.sh` (the cluster queue),
  `scripts/contact_redistribution/env_cluster.sh`, `diag/diag_effector.py`.

## Cluster queue still running when this was written (`jobs/cr_cluster_queue.sh`, logs `results/logs/cr_*.log`)
Order: c1_spat (done) → c1_jaw → c1_spoon → c1_knife → c2_jaw → c2_spat → c1/c2 goal-only 2× budget (`_goal2x`) →
c1/c2 180° with K = 3 and the 180° teachers (`_180`) → real-teacher runs (`_real1/_real2`) → no-wall ablations.
If it finishes, its outputs are in `results/contact_redistribution/plans/<run>/` on the cluster home
(`~/git/opportunistic_manipulation`); `git add -f` the JSON files and the `videos/` there, or rerun the same
commands on the PC with `--backend cuda` (about 25 min per cuboid/effector on the 3080; the queue file lists the
exact arguments). Do not run both: the resume logic reuses any existing `<method>_<graph>.json`.

## Next steps on the PC (priority order)
1. Run the queue entries with `--backend cuda` through `scripts/guard/launch.sh` (see CLAUDE.md), starting with
   `c1_jaw` (v2 numbers for the jaw on the same code as the tools), then the tools, `_goal2x`, `_180`.
2. Tool mode: if success stays 0 with yaw error ≈ 20–30°, the remaining failure is plan quality / drift, not
   geometry: try K = 3 for tools (`--K 3`), a smaller `dist` bound for tools, or a drift term weight. Inspect with
   `trace_plan.py <run>` and the page's contact timelines.
3. Page: `bash scripts/contact_redistribution/refresh_page.sh` then republish `page/index.html` to the artifact URL
   above (media map = every file in `page/media/`). The "complexity" chart (page §5) and the self-evaluation fill
   in automatically as `_180` and `_goal2x` runs finish; the research question is only supported if the
   functional–goal-only gap widens with task complexity at matched budget.
4. Harder tasks that would motivate the pipeline better than the 90° turn (not implemented): stand a flat object
   on its side (support changes table → wall edge, pivot maintained while the push height rises), retrieve from a
   corner (order of functions matters), tall object that tips unless the resisting contact is low.
5. PPO only on the PC, and only after the planner has a margin (PLAN §9.5): BC cannot replay the demos.

## Environment on the cluster (for reference)
`source scripts/contact_redistribution/env_cluster.sh` (uv venv `~/venvs/opman`, lavapipe Vulkan for videos).
Launch long jobs with `setsid nohup ... & disown`; a tool-call interrupt otherwise reaches the process group (that
is why the first c1_spat run hung in `pool.join`). Never start `PoolSim` from a script without a
`if __name__ == "__main__":` guard (spawn re-imports the main module).
