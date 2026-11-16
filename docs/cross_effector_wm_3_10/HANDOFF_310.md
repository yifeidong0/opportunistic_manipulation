# Phase 3.10 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-16 22:20 CET. Page: https://claude.ai/artifact/ELeaxndnzGYUF1U9SD28j6 v9 (rebuild `python3 scripts/v310/cover310.py --json results/phase_3_10/analysis/cover310.json && python3 scripts/v310/anal310.py && python3 scripts/v310/vidpage310.py && python3 scripts/v310/site310.py` (VIDS_PENDING=1 while videos render), republish results/phase_3_10/artifact/index.html with the same file path and the videos/ files listed in results/phase_3_10/artifact/videos.json). Status: **running (Claude Code execution started 13:00; minimum active window to 2026-11-17 01:00).** All evaluation runs FINAL (development 22:12, holdout 22:03). Gate B not met; **Gate C recorded 22:12 (commit 840bc10b): ours310 NOT promoted** (face 19 vs 27 of 87 paired, 2 / 10, p = 0.039); **Gate D: tie** (197 vs 199 of 287 trial-seed pairs over two seeds, sign-flip p = 0.86; face 26 vs 31 of 96, p = 0.23); shadow-audit failure decomposition FINAL (RESULTS §8). Running: same-trial comparison video cmp310 (jobs/p36v_cmp310.txt) and video-only anchor310 runs for the 3 × 3 mosaic (jobs/q310_mosx.txt: training-split dev trials seeds 1–3 + smoke/spare training-split trials; not part of any gate).

## Read first
PLAN_310.md (execution contract), RESULTS_310.md (§0 pre-registration, then results), METHOD_310.md (method as implemented), RUN_LOG_310.md (ledger). Phase 3.9 (hull physics) is closed: docs/cross_effector_wm_3_9/HANDOFF_39.md; its numbers are never pooled with Phase 3.10's.

## Running units and resume (every command skips outputs already on disk; resume = relaunch the queue, its .done file only skips launches and eval310 skips trials whose record exists)
```
# FINISHED (all records on disk): jobs/q310_dev.txt, jobs/q310_ours.txt, jobs/q310_vid.txt, jobs/q310_fix.txt (6 anchor non-face trials skipped
# by a duplicate job name in q310_dev.txt, re-run 22:07 under unique names). Lesson: job names must be unique per file (queue.py keys on them).
# RUNNING 22:08: same-trial comparison video (36 dev face trials x anchor / flat / oracle / ours, 2 x 2), then stack:
scripts/guard/launch.sh q310_cmpvid2 1G -- python scripts/guard/queue.py jobs/p36v_cmp310.txt --parallel 4 --min-free-gb 14   # relaunched 22:29 with the remaining-error sidebar line
VD=results/phase_3_10/videos/cmp310 bash scripts/v310/mkvid310.sh stack
# RUNNING 22:15: video-only anchor310 runs for the mosaic pool (results/phase_3_10/eval/{dev_s1,dev_s2,dev_s3,smoke,spare}/anchor310)
scripts/guard/launch.sh q310_mosx 1G -- python scripts/guard/queue.py jobs/q310_mosx.txt --parallel 6 --min-free-gb 14
# then the 3 x 3 mosaic of the frozen configuration (anchor310), >= 30 min:
MOSAIC_S=1800 bash scripts/v310/mkvid310.sh plan mosaic mos310 anchor310 dev dev_s1 dev_s2 dev_s3 smoke spare hold hold_s1
# RUNNING 22:24: 2 x 3 overview (6 slots, 219 s), then VD=results/phase_3_10/videos/ov310 bash scripts/v310/mkvid310.sh stack
scripts/guard/launch.sh q310_ovvid2 1G -- python scripts/guard/queue.py jobs/p36v_ov310.txt --parallel 1 --min-free-gb 14
# QUEUED (starts when q310_cmpvid2 ends): post-hoc development arm anchor310_k4 (top-4 shortlist, RESULTS §11), 102 face trials
scripts/guard/launch.sh q310_k4 1G -- python scripts/guard/queue.py jobs/q310_k4.txt --parallel 4 --min-free-gb 14
```
Finished: CF310 (results/phase_3_10/data/cf310, 295 roots), P310 play (results/phase_3_10/play/P310, 8 contexts), models results/phase_3_10/models/l2_310_{ft,rank}_s0 (+ diagnostics l2_310_ft_{f25,f50}_s0, l2_310_ft_s1), Gate B results/phase_3_10/analysis/gateB310*.json, coverage cover310.json, documentaries results/phase_3_10/videos/play.
Delete `jobs/<file>.done` before relaunching a queue (queue.py's .done can list killed jobs as done; outputs on disk are the truth).
Environment: simulation `opman` (CPU torch), GPU training `opman_gpu` (`--env opman_gpu`, OPLAY_DEVICE=cuda, OPLAY_GPU_FRACTION ≤ 0.9). Every eval/collection command needs OPLAY_OBJ_COLLISION=decomp (eval310 and cf310 assert it).

## Next
1. Videos: stack cmp310 when its 36 render jobs finish; plan and render the 3 × 3 mosaic (≥ 30 min) once q310_mosx is done, then the 2 × 3 overview (`bash scripts/v310/mkvid310.sh plan overview ov310 anchor310 dev hold`); QA frames and durations; stage with vidpage310.py (page.json per video dir); update interesting_results/310/README.md.
2. Paper (docs/cross_effector_wm_3_10/paper): holdout and MPC-only paragraphs, failure decomposition, abstract, contribution paragraph, limitations with mitigations, conclusion; regenerate nums310 / tables310 / figs310; `latexmk -pdf main.tex`; five pages; update PAPER_SKETCH_310.md; run the skill audits.
3. Close-out: final RESULTS reading, REPORT-style summary in HANDOFF, memory note.
