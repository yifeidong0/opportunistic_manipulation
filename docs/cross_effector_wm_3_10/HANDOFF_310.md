# Phase 3.10 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-17 05:55 CET. Page: https://claude.ai/artifact/ELeaxndnzGYUF1U9SD28j6 v16 (rebuild: `python3 scripts/v310/anal310.py && python3 scripts/v310/split310.py && python3 scripts/v310/vidpage310.py && VIDS_PENDING=1 python3 scripts/v310/site310.py`; publish index.html with the same path plus new videos/ files). Status: **running until at least 2026-11-17 09:00 (user request).** Pre-registered results final (Gate B not met, Gate C not promoted, Gate D tie). Overnight post-hoc round final on development (RESULTS §12, §14, §16–§18): no variant reaches the promotion bar (k4 26 vs 27/87; m48 25 vs 27; ws 21 vs 27; tip stopped, harmful); L1 re-fitted on 276k corrected-geometry ticks fails its offline gate; table-edge flip (scene + primitive v1–v4, edge-aware costs) leaves success unchanged on 90 edge trials (22 vs 22) and cuts objects lost (23 vs 32). Mosaic (30.1 min, in-domain / OOD, 20.1 min successes + 10.1 min failures) done and on the page as excerpts; full file interesting_results/310/videos/mos310/mosaic.mp4. Paper updated (five pages + references). **Running (jobs/q310_final.txt, 158 jobs, from 05:46):** FRESHFACE310 exploratory confirmation anchor310 vs anchor310_k4 (seed 0), EDGEFRESH310 edge_anchor310a vs edge_eflip310da (seed 0), anchor310_l1c on the development face-change panel; then record in RESULTS §12/§14/§17, rebuild the page, final reply.

## Read first
PLAN_310.md (execution contract), RESULTS_310.md (§0 pre-registration, then results), METHOD_310.md (method as implemented), RUN_LOG_310.md (ledger). Phase 3.9 (hull physics) is closed: docs/cross_effector_wm_3_9/HANDOFF_39.md; its numbers are never pooled with Phase 3.10's.

## Running units and resume (every command skips outputs already on disk; resume = relaunch the queue, its .done file only skips launches and eval310 skips trials whose record exists)
```
# All queues below use --global-prefix p --parallel 11 (all p* worker units together <= 11); relaunch the same line to resume (records on disk are skipped)
scripts/guard/launch.sh q310_post 1G -- python scripts/guard/queue.py jobs/q310_post.txt --parallel 11 --global-prefix p --min-free-gb 14     # k4 + m48 screening (kx/pool2 deprioritized)
scripts/guard/launch.sh q310_playL 1G -- python scripts/guard/queue.py jobs/q310_playL.txt --parallel 11 --global-prefix p --min-free-gb 14   # P310L play for the L1 fine-tune
scripts/guard/launch.sh q310_edge 1G -- python scripts/guard/queue.py jobs/q310_edge.txt --parallel 11 --global-prefix p --min-free-gb 14     # edge_anchor310 / edge_eflip310 on EDGEDEV310
scripts/guard/launch.sh q310_edgec 1G -- python scripts/guard/queue.py jobs/q310_edgec.txt --parallel 11 --global-prefix p --min-free-gb 14   # edge_eflip310c on EDGEDEV310
scripts/guard/launch.sh q310_ef2 1G -- python scripts/guard/queue.py jobs/q310_ef2.txt --parallel 11 --global-prefix p --min-free-gb 14     # edge flip v2 feasibility (scripted)
for j in A B C; do scripts/guard/launch.sh q310_mosvid$j 1G -- python scripts/guard/queue.py jobs/p36v_mos310$j.txt --parallel 11 --global-prefix p --min-free-gb 14; done   # mosaic slots
# mosaic stack when all 342 parts exist: VD=results/phase_3_10/videos/mos310 bash scripts/v310/mkvid310.sh stack
# L1 fine-tune after P310L (GPU, env opman_gpu): mkdir results/phase_3_10/models/l1_310c && cp results/phase_3_8/models/l1_38b/{ensemble.pt,config.json} there && echo '{"it": -1}' > .../train_state.json
#   then train38_l1.py --roots results/phase_3_10/play/P310L --out results/phase_3_10/models/l1_310c --steps 1500 --lr 3e-4; offline gate: scripts/v310/wmeval310.py (parts A and B as the WM videos)
# Never edit scripts/v310/eval310.py while its queues run: forks eval310f (fresh), eval310t (tip), eval310e (edge v1), eval310e2 (edge v2/v3) patch it at import.
```
Finished: CF310 (results/phase_3_10/data/cf310, 295 roots), P310 play (results/phase_3_10/play/P310, 8 contexts), models results/phase_3_10/models/l2_310_{ft,rank}_s0 (+ diagnostics l2_310_ft_{f25,f50}_s0, l2_310_ft_s1), Gate B results/phase_3_10/analysis/gateB310*.json, coverage cover310.json, documentaries results/phase_3_10/videos/play.
Delete `jobs/<file>.done` before relaunching a queue (queue.py's .done can list killed jobs as done; outputs on disk are the truth).
Environment: simulation `opman` (CPU torch), GPU training `opman_gpu` (`--env opman_gpu`, OPLAY_DEVICE=cuda, OPLAY_GPU_FRACTION ≤ 0.9). Every eval/collection command needs OPLAY_OBJ_COLLISION=decomp (eval310 and cf310 assert it).

## Next
1. Videos: stack cmp310 when its 36 render jobs finish; plan and render the 3 × 3 mosaic (≥ 30 min) once q310_mosx is done, then the 2 × 3 overview (`bash scripts/v310/mkvid310.sh plan overview ov310 anchor310 dev hold`); QA frames and durations; stage with vidpage310.py (page.json per video dir); update interesting_results/310/README.md.
2. Paper (docs/cross_effector_wm_3_10/paper): holdout and MPC-only paragraphs, failure decomposition, abstract, contribution paragraph, limitations with mitigations, conclusion; regenerate nums310 / tables310 / figs310; `latexmk -pdf main.tex`; five pages; update PAPER_SKETCH_310.md; run the skill audits.
3. Close-out: final RESULTS reading, REPORT-style summary in HANDOFF, memory note.
