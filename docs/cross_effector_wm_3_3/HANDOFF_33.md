# Phase 3.3 handoff

Updated 2026-11-09 01:05 CET (t0 22:09). **Status: RUNNING — final method a1 (Phase 3.2 method + arc_tip fix, pre-declared 00:57) on the full Phase 3.2 benchmark (queue q33_bench, 13 units, jobs/p33_bench.txt, records results/phase_3_3/eval/bench/a1/physical); dev b32 vs a1 completing on 3 units (q33_devfin). Expected benchmark end ≈ 04:30; then mosaic (scripts/v33/mosaic33.py), same-trial comparison (scripts/v33/compare33.py), RESULTS (scripts/v33/page33.py --final a1), page (scripts/v33/site33.py).**Status: RUNNING — combinations C1 / C2 vs b32 on the full dev set (queue q33_c12, jobs/p33_c12.txt); single-variant screens stopped (exploratory records kept); W33L / W33e retraining on the GPU; practice data paused at 29 trials.** Branch nov_5_contact_graph_2_13. Artifact page: https://claude.ai/artifact/9KYjvUm2xmQqwYeTJVkDKL (v4, 05:10; builder scripts/v33/site33.py; publish results/phase_3_3/artifact/page.html with files.json in batches ≤ 55 MB); video copies interesting_results/303 (README). Read PLAN_33.md, then RUN_LOG_33.md.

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
Combination run resume: `python3 scripts/v33/jobs33.py --set dev --subset all --ctrl b32 C1 C2 --name c12` then `scripts/guard/launch.sh q33_c12 1G -- python scripts/guard/queue.py jobs/p33_c12.txt --parallel 16 --global-prefix p33 --min-free-gb 6`.
Practice (WM data): `python3 scripts/v33/jobs33.py --set prac --subset all --ctrl b32 --name prac --per-job 4`, add `P33_DS=results/phase_3_3/practice` to each command (see RUN_LOG 22:33), queue as above.

Benchmark resume: `python3 scripts/v33/jobs33.py --set bench --subset all --ctrl a1 --name bench` then `scripts/guard/launch.sh q33_bench 1G -- python scripts/guard/queue.py jobs/p33_bench.txt --parallel 13 --global-prefix p33_bench --min-free-gb 6`.
Videos after the benchmark: `python scripts/v33/mosaic33.py --ctrl a1` → queue jobs/p33_mosaic.txt (one panel slot per job, 3G), then `bash results/phase_3_3/videos/mosaic_concat.sh` and stack the nine panels (as scripts/v32/stack32.sh); `python scripts/v33/compare33.py --ctrl a1` → jobs/p33_compare.txt.
