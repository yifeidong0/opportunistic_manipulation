# Phase 3.10 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-16 18:06 CET. Page: https://claude.ai/artifact/ELeaxndnzGYUF1U9SD28j6 (rebuild `python3 scripts/v310/cover310.py --json results/phase_3_10/analysis/cover310.json && python3 scripts/v310/anal310.py && python3 scripts/v310/vidpage310.py && python3 scripts/v310/site310.py`, republish results/phase_3_10/artifact/index.html with the same file path and the videos/ files listed in results/phase_3_10/artifact/videos.json). Status: **running (Claude Code execution started 13:00; minimum active window to 2026-11-17 01:00).** Gate A done; CF310 FINAL; Gate B FINAL, not met; coverage analysis FINAL offline (RESULTS §5). Development panel PARTIAL (anchor and flat face panels FINAL; oracle 100, ours310 90, ours310_ft 87 of 102 face records; anchor non-face 46 / 77; mpc310 queued). Holdout (Gate D) arms fixed 16:20 and queued behind the development jobs; do not read holdout numbers before Gate C is recorded in RESULTS. Videos: P310 documentaries FINAL (33.6 min), WM-vs-simulator FINAL (22.7 min). Shadow audit (15 failed anchor face trials, failure decomposition) running in the video slot.

## Read first
PLAN_310.md (execution contract), RESULTS_310.md (§0 pre-registration, then results), METHOD_310.md (method as implemented), RUN_LOG_310.md (ledger). Phase 3.9 (hull physics) is closed: docs/cross_effector_wm_3_9/HANDOFF_39.md; its numbers are never pooled with Phase 3.10's.

## Running units and resume (every command skips outputs already on disk; resume = relaunch the queue, its .done file only skips launches and eval310 skips trials whose record exists)
```
# development + holdout: jobs/q310_dev.txt (baselines, anchor non-face, mpc310, then the holdout lines in reverse order) and
# jobs/q310_ours.txt (ours310 / ours310_ft development, then the holdout lines forward); regenerate missing lines with scripts/v310/jobs310.py
scripts/guard/launch.sh q310_dev2 1G -- python scripts/guard/queue.py jobs/q310_dev.txt --parallel 5 --min-free-gb 14
scripts/guard/launch.sh q310_ours 1G -- python scripts/guard/queue.py jobs/q310_ours.txt --parallel 5 --min-free-gb 14
# videos (one CPU slot): documentaries, WM-vs-simulator parts 1 and 2 (OPLAY_WM_ROOTS=rest)
scripts/guard/launch.sh q310_vid 1G -- python scripts/guard/queue.py jobs/q310_vid.txt --parallel 1 --min-free-gb 14
# comparison / mosaic videos after the panels are complete: bash scripts/v310/mkvid310.sh plan compare <name> dev anchor310 flat310 ours310 oracle310 --grid2,
# then run jobs/p36v_<name>.txt through queue.py, then VD=results/phase_3_10/videos/<name> bash scripts/v310/mkvid310.sh stack
```
Finished: CF310 (results/phase_3_10/data/cf310, 295 roots), P310 play (results/phase_3_10/play/P310, 8 contexts), models results/phase_3_10/models/l2_310_{ft,rank}_s0 (+ diagnostics l2_310_ft_{f25,f50}_s0, l2_310_ft_s1), Gate B results/phase_3_10/analysis/gateB310*.json, coverage cover310.json, documentaries results/phase_3_10/videos/play.
Delete `jobs/<file>.done` before relaunching a queue (queue.py's .done can list killed jobs as done; outputs on disk are the truth).
Environment: simulation `opman` (CPU torch), GPU training `opman_gpu` (`--env opman_gpu`, OPLAY_DEVICE=cuda, OPLAY_GPU_FRACTION ≤ 0.9). Every eval/collection command needs OPLAY_OBJ_COLLISION=decomp (eval310 and cf310 assert it).

## Next
1. Gate C when the development face panel is complete (≈ 19:00): `python3 scripts/v310/anal310.py`; primary contrast dev_face:ours310 vs anchor310 (valid under both), object loss on dev_all within 3 pp; record the decision in RESULTS before reading any holdout number. mpc310 vs anchor310 is the secondary (hierarchy) contrast.
2. Gate D runs automatically behind development (arms fixed in RESULTS §0 addendum); analyse once complete (hold_s0, hold_s1, hold_face_s0 panels; trial-clustered sign-flip over both seeds).
3. Videos: WM part 2, then same-trial comparisons (anchor / flat / ours / oracle, 2 × 2) on dev, the 2 × 3 overview and the 3 × 3 mosaic of the frozen configuration (dev + holdout records); QA frames and durations; stage with vidpage310.py; update interesting_results/310/README.md.
4. Paper (docs/cross_effector_wm_3_10/paper): fill the closed-loop results, abstract, contribution paragraph, limitations and conclusion; `latexmk -pdf main.tex`; five pages; update PAPER_SKETCH_310.md.
