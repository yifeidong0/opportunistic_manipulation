# Phase 3.10 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-16 14:31 CET. Page: https://claude.ai/artifact/ELeaxndnzGYUF1U9SD28j6 (v1 13:40; rebuild `python3 scripts/v310/anal310.py && python3 scripts/v310/site310.py`, republish results/phase_3_10/artifact/index.html). Status: **running (Claude Code execution started 13:00; minimum active window to 2026-11-17 01:00).** Gate A done with one negative finding (same-state rollouts are not reproducible after restore; RESULTS §1.3). Running (14:31): q310_dev2 (development baselines, 5 workers), q310_cf2 (CF310, 5 workers, 154 / 295 roots), q310_play (P310 documentary play, 1 worker), watcher p310_after_cf.

## Read first
PLAN_310.md (execution contract), RESULTS_310.md (§0 pre-registration, then results), METHOD_310.md (method as implemented), RUN_LOG_310.md (ledger). Phase 3.9 (hull physics) is closed: docs/cross_effector_wm_3_9/HANDOFF_39.md; its numbers are never pooled with Phase 3.10's.

## Running units and resume (every command skips outputs already on disk; resume = regenerate job lines, then relaunch)
```
# development baselines (anchor310 / flat310 / oracle310 on the 102 face-change dev trials, anchor310 on the 77 other dev trials)
python3 scripts/v310/jobs310.py --set face --ctrls anchor310 flat310 oracle310 --chunk 3 > jobs/q310_dev.txt; python3 scripts/v310/jobs310.py --set dev_nonface --ctrls anchor310 --chunk 3 >> jobs/q310_dev.txt
scripts/guard/launch.sh q310_dev 1G -- python scripts/guard/queue.py jobs/q310_dev.txt --parallel 3 --min-free-gb 14
# counterfactual dual-graph collection CF310 (295 TRAIN310 roots, D = 6 decisions each; outputs results/phase_3_10/data/cf310/<id>.npz/.json)
scripts/guard/launch.sh q310_cf 1G -- python scripts/guard/queue.py jobs/q310_cf.txt --parallel 3 --min-free-gb 14     # jobs file is static; finished ids are skipped by cf310.py
```
Delete `jobs/<file>.done` before relaunching a queue (queue.py's .done can list killed jobs as done; outputs on disk are the truth).
Environment: simulation `opman` (CPU torch), GPU training `opman_gpu` (`--env opman_gpu`, OPLAY_DEVICE=cuda, OPLAY_GPU_FRACTION ≤ 0.9). Every eval/collection command needs OPLAY_OBJ_COLLISION=decomp (eval310 and cf310 assert it).

## Next
1. When CF310 is done: `scripts/guard/launch.sh p310_l2_ft 8G --env opman_gpu --wait -- env OPLAY_DEVICE=cuda OPLAY_GPU_FRACTION=0.8 OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v310/train310_l2.py train --variant ft --tag 310_ft_s0` and the same with `--variant rank --tag 310_rank_s0`; Gate B: `... train310_l2.py eval --models 38b_all_s0 310_ft_s0 310_rank_s0 --out results/phase_3_10/analysis/gateB310.json`.
2. Register ours310 (l2 310_rank_s0) and ours310_ft (l2 310_ft_s0) in CONTROLLERS_310.json (l2_root results/phase_3_10/models), dev jobs for both on the face trials and ours310 on the non-face trials; Gate C per RESULTS §0.
3. Gate D once on HOLD310 (2 seeds), videos, page, paper PDF.
