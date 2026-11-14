# Phase 3.9 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-14 06:06 CET. Status: **running — q39_main4 (10 CPU workers) works through jobs/q39_main.txt in file order: DEV39 hyb39_m39 (H3, running) → hyb39_t99g (top99 + optimized grasp) → sweeps hyb39_tg_edge3 / _re5 / _ch120 (PLAN §5d) → ours36 DEV39 reference → LOCKED39 ours38b_s → LOCKED39 ours36. q39_vid (1 worker) renders videos. Nothing on the GPU.**

## What exists
- Instructions: CLAUDE_INSTRUCTIONS_39.md (user, 00:30). Plan: PLAN_39.md (H1–H4 written before any run; §5b freeze rule written before any variant result; §5c sweep stage written before any sweep result). Method: METHOD_39.md. Results: RESULTS_39.md. Ledger: RUN_LOG_39.md.
- Domain randomization: src/opportunistic_play/phase39/dr39.py (ranges in PLAN §2), wired into scripts/v38/eval38.py and scripts/v36/eval36.py through the trial field `phys` (simulator randomized; planners get the nominal object). Env vars OPLAY_MANIFEST, OPLAY_CATALOG select FULL39 and CATALOG_39.
- Grasp bank CATALOG_39.json (233 grasps, 20 core tools); grasp choice GRASP_OPT_39.json (RESULTS §2b).
- Benchmark MANIFEST_39_full.json: 521 trials; DEV39_ids.txt (180), LOCKED39_ids.txt (341). Also TRAIN39 (236 training-split trials, MANIFEST_39_train.json) and the physics probe (MANIFEST_39_drprobe.json, 24 trials = 8 DEV39 trials × 3 physics draws, for videos only).
- Models: results/phase_3_9/models/l1_39 (tick model, fixture yaw), results/phase_3_8/models/l2_39all_s0 (macro model).
- Controllers: docs/cross_effector_wm_3_9/CONTROLLERS_39.json (merged into eval38's controller table).

## Results so far (DEV39, 180 trials, seed 0; RESULTS §5)
- ours38b_s 109; hyb39_top99 116 (kept); hyb39_sig10 107 (not kept); hyb39_gopt 125 (kept, p 0.007). hyb39_m39, hyb39_t99g, sweeps, ours36 pending.

## Resume (each command skips finished outputs)
```
scripts/guard/launch.sh q39_main4 1G -- python scripts/guard/queue.py jobs/q39_main.txt --parallel 10 --min-free-gb 14
bash scripts/v39/cmp39.sh dev39 ours38b_s <ctrl>      # paired table → results/phase_3_9/analysis/cmp_ours38b_s_<ctrl>_dev39.json
python scripts/v39/jobs39.py --set dev39|locked39 --ctrls <ctrl> --chunk 3 >> jobs/q39_main.txt   # jobs for missing records only
```
Evaluation on FULL39: prefix every eval38 command with `OPLAY_MANIFEST=docs/cross_effector_wm_3_9/MANIFEST_39_full.json OPLAY_CATALOG=docs/cross_effector_wm_3_9/CATALOG_39.json`.

## Next (decision order)
1. hyb39_gopt, hyb39_m39 vs ours38b_s (§5b rule) → RESULTS §5.2–5.3; ours36 reference → §5.4.
2. hyb39_t99g vs ours38b_s / hyb39_top99 / hyb39_gopt; sweeps vs hyb39_t99g (§5d rule) → §5.5.
3. Freeze ours39 by §5d (define it as `ours39` in CONTROLLERS_39.json; if two or more additions to hyb39_t99g are kept, run the full combination once on DEV39 first).
4. Queue LOCKED39 jobs for ours39; when all three LOCKED39 controllers are complete, run the paired comparisons (H4) → RESULTS §6.
5. Videos (PLAN §6; scripts/v39/plans39.py → mosaic36 --plan → jobs rewritten to scripts/v39/video39.py and appended to jobs/q39_vid.txt; ≤ 1 CPU worker while the queue holds 10), page scripts/v39/site39.py, interesting_results/309.
   Video queue resume: `scripts/guard/launch.sh q39_vid 1G -- python scripts/guard/queue.py jobs/q39_vid.txt --parallel 1 --min-free-gb 14`.
6. Gate D on LOCKED38 (Phase 3.8) still awaits the user's decision; never run it without consent.
