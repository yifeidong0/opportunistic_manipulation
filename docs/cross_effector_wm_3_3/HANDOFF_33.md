# Phase 3.3 handoff

Updated 2026-11-08 22:35 CET (t0 22:09). **Status: RUNNING — development screening (rounds 1-2 on the dev set).** Branch nov_5_contact_graph_2_13. Read PLAN_33.md, then RUN_LOG_33.md.

## Code
- `scripts/v33/devset33.py` → `docs/cross_effector_wm_3_3/DEVSET_33.json` (198 dev trials, disjoint scenes, seen non-matrix grasps).
- `scripts/v33/eval33.py` (physical-only evaluator, planner intent log in each record), `scripts/v33/jobs33.py` (job lists), `scripts/v33/summ33.py` (paired summaries),
  `scripts/v33/video33.py` (renderer for 3.3 records).
- Controllers: `docs/cross_effector_wm_3_3/CONTROLLERS_33.json` (append-only; b32 = Phase 3.2 method). Planner options: `src/opportunistic_play/planning/mpc33.py`
  (MPC33 = MPC210 + flags; selected by planner flag `mpc33`).

## Resume (all jobs through scripts/guard; records are atomic and skipped when present)
Rebuild the remaining jobs from disk and relaunch, e.g. round 1:
`python3 scripts/v33/jobs33.py --set dev --subset all --ctrl b32 --name r1b; python3 scripts/v33/jobs33.py --set dev --subset slot0 --ctrl c1 f1 s1 w1 --name r1v`
then `scripts/guard/launch.sh q33_r1 1G -- python scripts/guard/queue.py jobs/p33_r1v.txt --parallel 16 --global-prefix p33 --min-free-gb 6` (same for r1b, r2).
Summary: `python scripts/v33/summ33.py --set dev --ref b32`.
