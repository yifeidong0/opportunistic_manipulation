# Phase 3.10 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-16 16:00 CET. Page: https://claude.ai/artifact/ELeaxndnzGYUF1U9SD28j6 (rebuild `python3 scripts/v310/anal310.py && python3 scripts/v310/site310.py`, republish results/phase_3_10/artifact/index.html with the same file path). Status: **running (Claude Code execution started 13:00; minimum active window to 2026-11-17 01:00).** Gate A done (negative restore finding, RESULTS §1.3). CF310 FINAL (295 / 295 roots, 15:43). Gate B FINAL and **not met** (RESULTS §4): neither fine-tuned macro model ranks the held-out same-state candidates better than the anchor's. Development panel PARTIAL (≈ 60 % of the face-change baselines). Running (16:00): q310_dev (unit q310_dev2, 5 workers), q310_ours (5 workers, ours310 + ours310_ft, launched by the watcher 15:53), q310_gpudiag (1 GPU job at a time, Gate B diagnostics). P310 documentary play FINAL (8 / 8 contexts, 14:39).

## Read first
PLAN_310.md (execution contract), RESULTS_310.md (§0 pre-registration, then results), METHOD_310.md (method as implemented), RUN_LOG_310.md (ledger). Phase 3.9 (hull physics) is closed: docs/cross_effector_wm_3_9/HANDOFF_39.md; its numbers are never pooled with Phase 3.10's.

## Running units and resume (every command skips outputs already on disk; resume = regenerate job lines, then relaunch)
```
# development baselines (anchor310 / flat310 / oracle310 on the 102 face-change dev trials, anchor310 on the 77 other dev trials)
python3 scripts/v310/jobs310.py --set face --ctrls anchor310 flat310 oracle310 --chunk 3 > jobs/q310_dev.txt; python3 scripts/v310/jobs310.py --set dev_nonface --ctrls anchor310 --chunk 3 >> jobs/q310_dev.txt
scripts/guard/launch.sh q310_dev2 1G -- python scripts/guard/queue.py jobs/q310_dev.txt --parallel 5 --min-free-gb 14
# ours310 / ours310_ft development runs (job file written by scripts/v310/after_cf310.sh; eval310.py skips trials whose record exists)
scripts/guard/launch.sh q310_ours 1G -- python scripts/guard/queue.py jobs/q310_ours.txt --parallel 5 --min-free-gb 14
# Gate B diagnostics (GPU, one job at a time; skip lines whose output exists)
scripts/guard/launch.sh q310_gpudiag 1G -- python scripts/guard/queue.py jobs/q310_gpudiag.txt --parallel 1 --min-free-gb 14
```
Finished: CF310 (results/phase_3_10/data/cf310, 295 roots), P310 play (results/phase_3_10/play/P310, 8 contexts), fine-tuned macro models results/phase_3_10/models/l2_310_{ft,rank}_s0, Gate B results/phase_3_10/analysis/gateB310.json.
Delete `jobs/<file>.done` before relaunching a queue (queue.py's .done can list killed jobs as done; outputs on disk are the truth).
Environment: simulation `opman` (CPU torch), GPU training `opman_gpu` (`--env opman_gpu`, OPLAY_DEVICE=cuda, OPLAY_GPU_FRACTION ≤ 0.9). Every eval/collection command needs OPLAY_OBJ_COLLISION=decomp (eval310 and cf310 assert it).

## Next
1. Gate C when the development panel is complete (≈ 20:00 at 10 workers): `python3 scripts/v310/anal310.py`, primary contrast dev_face:ours310 vs anchor310 (valid under both), object loss on dev_all within 3 pp; record the decision in RESULTS §5 before any HOLD310 run.
2. Gate D once on HOLD310 with the configuration frozen after Gate C: `python3 scripts/v310/jobs310.py --set hold --ctrls <frozen> anchor310 --chunk 3` (seeds 0 and 1) and oracle310 seed 0 on the hold face-change trials.
3. Videos (in freed CPU slots): P310 play documentary (scripts/v38/playvid38.py per context, ≥ 20 min), WM-vs-simulator (scripts/v310/wmvid310.py, ≥ 20 min), same-start comparisons and the 3 × 3 mosaic (scripts/v310/plans310.py); copy to interesting_results/310 with a README.
4. Paper: abstract, introduction, results, limitations and conclusion in docs/cross_effector_wm_3_10/paper; compile the five-page PDF; update PAPER_SKETCH_310.md.
