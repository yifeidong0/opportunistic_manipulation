# Phase 3.10 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-16 22:52 CET. Page: https://claude.ai/artifact/ELeaxndnzGYUF1U9SD28j6 v10 (rebuild `python3 scripts/v310/cover310.py --json results/phase_3_10/analysis/cover310.json && python3 scripts/v310/anal310.py && python3 scripts/v310/split310.py && python3 scripts/v310/vidpage310.py && VIDS_PENDING=1 python3 scripts/v310/site310.py`, republish results/phase_3_10/artifact/index.html with the same file path and the videos/ files listed in results/phase_3_10/artifact/videos.json). Status: **running; the user asked (22:30) to keep improving the pipeline until 2026-11-17 08:00** and for a 3 × 3 in-domain / OOD mosaic (first 20 min successes, last 10 min failures) plus an in-domain vs OOD table of the methods (done: RESULTS §13). Pre-registered phase results are final (Gate B not met; Gate C not promoted; Gate D tie; RESULTS §2–§10). Overnight round (post-hoc, RESULTS §11, §12, §14): screening arms k4 / m48 / kx / pool2 on the 102 development face-change trials; corrected-geometry play P310L (60 contexts) for an L1 fine-tune (l1_310c, then offline gate on the 226 held-out segments with scripts/v310/wmeval310.py, then arm anchor310_l1c); confirmation of any winner on FRESHFACE310 (120 untouched face-change trials, scripts/v310/eval310f.py; eval310.py is not edited while its queues run).

## Read first
PLAN_310.md (execution contract), RESULTS_310.md (§0 pre-registration, then results), METHOD_310.md (method as implemented), RUN_LOG_310.md (ledger). Phase 3.9 (hull physics) is closed: docs/cross_effector_wm_3_9/HANDOFF_39.md; its numbers are never pooled with Phase 3.10's.

## Running units and resume (every command skips outputs already on disk; resume = relaunch the queue, its .done file only skips launches and eval310 skips trials whose record exists)
```
# FINISHED (all records on disk): jobs/q310_dev.txt, jobs/q310_ours.txt, jobs/q310_vid.txt, jobs/q310_fix.txt (6 anchor non-face trials skipped
# by a duplicate job name in q310_dev.txt, re-run 22:07 under unique names). Lesson: job names must be unique per file (queue.py keys on them).
# RUNNING 22:08: same-trial comparison video (36 dev face trials x anchor / flat / oracle / ours, 2 x 2), then stack:
scripts/guard/launch.sh q310_cmpvid2 1G -- python scripts/guard/queue.py jobs/p36v_cmp310.txt --parallel 4 --min-free-gb 14   # relaunched 22:29 with the remaining-error sidebar line
VD=results/phase_3_10/videos/cmp310 bash scripts/v310/mkvid310.sh stack
# RUNNING 22:15: video-only anchor310 runs for the mosaic pool (results/phase_3_10/eval/{dev_s1..dev_s5,smoke,spare}/anchor310; seeds 4-5 appended 22:38)
scripts/guard/launch.sh q310_mosx 1G -- python scripts/guard/queue.py jobs/q310_mosx.txt --parallel 6 --min-free-gb 14
# then the time-based 3 x 3 mosaic (panels 1-6 in-domain, 7-9 OOD; 20 min successes then 10 min failures):
python3 scripts/v310/plans310.py mosaic_t mos310 anchor310 dev dev_s1 dev_s2 dev_s3 dev_s4 dev_s5 smoke spare hold hold_s1 && python3 scripts/v36/mosaic36.py --plan results/phase_3_10/videos/mos310/plan.json
#   (then rewrite jobs/p36v_mos310.txt as mkvid310.sh plan does: video36 -> video310, OMP 1, decomp), render with --global-prefix p, VD=results/phase_3_10/videos/mos310 bash scripts/v310/mkvid310.sh stack
# RUNNING 22:38 / 22:47 (both with --global-prefix p --parallel 11: together with every other p* worker unit at most 11):
scripts/guard/launch.sh q310_post 1G -- python scripts/guard/queue.py jobs/q310_post.txt --parallel 11 --global-prefix p --min-free-gb 14     # k4, m48, kx, pool2 screening
scripts/guard/launch.sh q310_playL 1G -- python scripts/guard/queue.py jobs/q310_playL.txt --parallel 11 --global-prefix p --min-free-gb 14   # P310L play
# L1 fine-tune after P310L (GPU, one job): mkdir results/phase_3_10/models/l1_310c; cp results/phase_3_8/models/l1_38b/{ensemble.pt,config.json} there;
#   echo '{"it": -1}' > .../train_state.json; scripts/guard/launch.sh p310_l1c 8G -- env OPLAY_DEVICE=cuda ... python scripts/v38/train38_l1.py --roots results/phase_3_10/play/P310L --out results/phase_3_10/models/l1_310c --steps 1500 --lr 3e-4 (env opman_gpu)
```
Finished: CF310 (results/phase_3_10/data/cf310, 295 roots), P310 play (results/phase_3_10/play/P310, 8 contexts), models results/phase_3_10/models/l2_310_{ft,rank}_s0 (+ diagnostics l2_310_ft_{f25,f50}_s0, l2_310_ft_s1), Gate B results/phase_3_10/analysis/gateB310*.json, coverage cover310.json, documentaries results/phase_3_10/videos/play.
Delete `jobs/<file>.done` before relaunching a queue (queue.py's .done can list killed jobs as done; outputs on disk are the truth).
Environment: simulation `opman` (CPU torch), GPU training `opman_gpu` (`--env opman_gpu`, OPLAY_DEVICE=cuda, OPLAY_GPU_FRACTION ≤ 0.9). Every eval/collection command needs OPLAY_OBJ_COLLISION=decomp (eval310 and cf310 assert it).

## Next
1. Videos: stack cmp310 when its 36 render jobs finish; plan and render the 3 × 3 mosaic (≥ 30 min) once q310_mosx is done, then the 2 × 3 overview (`bash scripts/v310/mkvid310.sh plan overview ov310 anchor310 dev hold`); QA frames and durations; stage with vidpage310.py (page.json per video dir); update interesting_results/310/README.md.
2. Paper (docs/cross_effector_wm_3_10/paper): holdout and MPC-only paragraphs, failure decomposition, abstract, contribution paragraph, limitations with mitigations, conclusion; regenerate nums310 / tables310 / figs310; `latexmk -pdf main.tex`; five pages; update PAPER_SKETCH_310.md; run the skill audits.
3. Close-out: final RESULTS reading, REPORT-style summary in HANDOFF, memory note.
