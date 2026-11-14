# Phase 3.9 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-14 10:21 CET. Status: **running — ours39 FROZEN (= hyb39_gopt, 09:03); LOCKED39 ours39 complete (341 / 341, records not yet compared); q39_main6 (10 CPU workers): LOCKED39 ours38b_s → ours36, then the remaining ours36 DEV39 reference jobs; a watcher runs both H4 comparisons when both baselines have 341 records. q39_vid2 (1 worker): ours39 3×3 mosaic (mos39, 90 episode renders from LOCKED39) and 2×3 overview (ov39). D3 done (RESULTS §5.7). Nothing on the GPU.**

## What exists
- Instructions: CLAUDE_INSTRUCTIONS_39.md (user, 00:30). Plan: PLAN_39.md (H1–H4 written before any run; §5b freeze rule written before any variant result; §5c sweep stage written before any sweep result). Method: METHOD_39.md. Results: RESULTS_39.md. Ledger: RUN_LOG_39.md.
- Domain randomization: src/opportunistic_play/phase39/dr39.py (ranges in PLAN §2), wired into scripts/v38/eval38.py and scripts/v36/eval36.py through the trial field `phys` (simulator randomized; planners get the nominal object). Env vars OPLAY_MANIFEST, OPLAY_CATALOG select FULL39 and CATALOG_39.
- Grasp bank CATALOG_39.json (233 grasps, 20 core tools); grasp choice GRASP_OPT_39.json (RESULTS §2b).
- Benchmark MANIFEST_39_full.json: 521 trials; DEV39_ids.txt (180), LOCKED39_ids.txt (341). Also TRAIN39 (236 training-split trials, MANIFEST_39_train.json) and the physics probe (MANIFEST_39_drprobe.json, 24 trials = 8 DEV39 trials × 3 physics draws, for videos only).
- Models: results/phase_3_9/models/l1_39 (tick model, fixture yaw), results/phase_3_8/models/l2_39all_s0 (macro model).
- Controllers: docs/cross_effector_wm_3_9/CONTROLLERS_39.json (merged into eval38's controller table).

## Results so far (DEV39, 180 trials, seed 0; RESULTS §5)
- ours38b_s 109; hyb39_top99 116; hyb39_sig10 107; hyb39_gopt 125 (p 0.007); hyb39_m39 111; hyb39_t99g 118; sweeps on hyb39_gopt 123 / 124 / 125 → **ours39 = hyb39_gopt** (PLAN §5e, §5g). ours36 DEV39 99 / 180 so far.

## Resume (each command skips finished outputs)
```
scripts/guard/launch.sh q39_main6 1G -- python scripts/guard/queue.py jobs/q39_main.txt --parallel 10 --min-free-gb 14
bash scripts/v39/cmp39.sh dev39 ours38b_s <ctrl>      # paired table → results/phase_3_9/analysis/cmp_ours38b_s_<ctrl>_dev39.json
python scripts/v39/jobs39.py --set dev39|locked39 --ctrls <ctrl> --chunk 3 >> jobs/q39_main.txt   # jobs for missing records only
```
Evaluation on FULL39: prefix every eval38 command with `OPLAY_MANIFEST=docs/cross_effector_wm_3_9/MANIFEST_39_full.json OPLAY_CATALOG=docs/cross_effector_wm_3_9/CATALOG_39.json`.

## Next (decision order)
1. When LOCKED39 has all 341 records for ours39, ours38b_s and ours36: `bash scripts/v39/cmp39.sh locked39 ours38b_s ours39 results/phase_3_9/analysis/cmp_ours38b_s_ours39_locked39.json` and the same for ours36 → RESULTS §6, H4 verdict (threshold +5 pp vs both). No change to ours39 after LOCKED39 records are read.
2. D3 done (22 vs 15 / 56, RESULTS §5.7).
3. ours36 DEV39 reference → RESULTS §5.4.
4. Videos (PLAN §6): 3×3 mosaic and 2×3 overview of ours39 (LOCKED39 + DEV39 hyb39_gopt records), three-controller comparison on LOCKED39 (ours36 / ours38b_s / ours39), failure clips; plans via scripts/v39/plans39.py → scripts/v36/mosaic36.py --plan → jobs rewritten to scripts/v39/video39.py (jobs/q39_vid.txt; 1 worker while 10 run). Done: cmp39_top99, cmp39_gopt, probe39 (compare.mp4 assembled), grasp sheets.
5. Page: `python scripts/v39/site39.py` → results/phase_3_9/artifact; publish only when no bdex unit runs; copy videos to interesting_results/309 with a README.
6. REPORT_39.md final (draft exists), CLAUDE memory note, Gate D on LOCKED38 still awaits the user.
