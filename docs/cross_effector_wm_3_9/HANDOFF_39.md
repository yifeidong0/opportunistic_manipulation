# Phase 3.9 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-14 14:01 CET. Status: **results final on seed 0 — H4 MET on LOCKED39: ours39 250 / 341 vs ours38b_s 231 and ours36 230 (+5.6 / +5.9 pp, both p 0.009; RESULTS §6). ours36 DEV39 reference final (123 / 180, above ours38b_s, level with ours39's configuration; RESULTS §5.4). Running: q39_s1c (pre-registered seed-1 replication of LOCKED39, PLAN §5h; 10 workers; 240 / 341 trials with all three controllers at 14:01 (PARTIAL: ours39 164, ours38b_s 157, ours36 158), ≈ 14:45 at the measured rate). All videos assembled and QA'd; page built locally (results/phase_3_9/artifact, 245 MB, 65 files), not yet published; copies in interesting_results/309. Watcher bhjx33dqe runs pool39.py and cmp39.sh locked39_s1 when seed 1 is complete. Disk: 17 GB free.**

## What exists
- Instructions: CLAUDE_INSTRUCTIONS_39.md (user, 00:30). Plan: PLAN_39.md (H1–H4 written before any run; §5b freeze rule written before any variant result; §5c sweep stage written before any sweep result). Method: METHOD_39.md. Results: RESULTS_39.md. Ledger: RUN_LOG_39.md.
- Domain randomization: src/opportunistic_play/phase39/dr39.py (ranges in PLAN §2), wired into scripts/v38/eval38.py and scripts/v36/eval36.py through the trial field `phys` (simulator randomized; planners get the nominal object). Env vars OPLAY_MANIFEST, OPLAY_CATALOG select FULL39 and CATALOG_39.
- Grasp bank CATALOG_39.json (233 grasps, 20 core tools); grasp choice GRASP_OPT_39.json (RESULTS §2b).
- Benchmark MANIFEST_39_full.json: 521 trials; DEV39_ids.txt (180), LOCKED39_ids.txt (341). Also TRAIN39 (236 training-split trials, MANIFEST_39_train.json) and the physics probe (MANIFEST_39_drprobe.json, 24 trials = 8 DEV39 trials × 3 physics draws, for videos only).
- Models: results/phase_3_9/models/l1_39 (tick model, fixture yaw), results/phase_3_8/models/l2_39all_s0 (macro model).
- Controllers: docs/cross_effector_wm_3_9/CONTROLLERS_39.json (merged into eval38's controller table).

## Results so far (DEV39, 180 trials, seed 0; RESULTS §5)
- ours38b_s 109; hyb39_top99 116; hyb39_sig10 107; hyb39_gopt 125 (p 0.007); hyb39_m39 111; hyb39_t99g 118; sweeps on hyb39_gopt 123 / 124 / 125 → **ours39 = hyb39_gopt** (PLAN §5e, §5g). ours36 DEV39 reference: last jobs running (RESULTS §5.4).

## Untouched test LOCKED39 (341 trials, seed 0; RESULTS §6) — FINAL
- ours39 250, ours38b_s 231, ours36 230; paired wins / losses 34 / 15 and 37 / 17 (exact McNemar p 0.009 each); valid under both: +19 (p 0.004), +21 (p 0.002). Gain in yaw goals and reposition; face-change goals level (28 vs 25 / 25 of 93); mostly training-split tools. LOCKED39 is now *previously evaluated*.
- Seed-1 replication (PLAN §5h, written before any seed-1 job): records results/phase_3_9/eval/locked39_s1/<ctrl>; when complete run `bash scripts/v39/cmp39.sh locked39_s1 ours38b_s ours39` (check cmp38 accepts the set name; else pass the eval dir) and pool both seeds → RESULTS §6b.

## Resume (each command skips finished outputs)
```
scripts/guard/launch.sh q39_main6 1G -- python scripts/guard/queue.py jobs/q39_main.txt --parallel 10 --min-free-gb 14
scripts/guard/launch.sh q39_s1c 1G -- python scripts/guard/queue.py jobs/q39_s1.txt --parallel 10 --min-free-gb 14     # seed-1 LOCKED39 (regenerate missing jobs: jobs39.py --set locked39 --seed 1)
scripts/guard/launch.sh q39_vid3 1G -- python scripts/guard/queue.py jobs/p36v_cmp39_final.txt --parallel 4 --min-free-gb 14  # then VD=results/phase_3_9/videos/cmp39_final bash scripts/v36/stack36.sh
bash scripts/v39/cmp39.sh dev39 ours38b_s <ctrl>      # paired table → results/phase_3_9/analysis/cmp_ours38b_s_<ctrl>_dev39.json
python scripts/v39/jobs39.py --set dev39|locked39 --ctrls <ctrl> --chunk 3 >> jobs/q39_main.txt   # jobs for missing records only
```
Evaluation on FULL39: prefix every eval38 command with `OPLAY_MANIFEST=docs/cross_effector_wm_3_9/MANIFEST_39_full.json OPLAY_CATALOG=docs/cross_effector_wm_3_9/CATALOG_39.json`.

## Next (decision order)
1. Seed 1 complete → `python scripts/v39/pool39.py --json results/phase_3_9/analysis/pool39_locked39.json`; `bash scripts/v39/cmp39.sh locked39_s1 <ours38b_s|ours36> ours39 results/phase_3_9/analysis/cmp_<b>_ours39_locked39_s1.json` → RESULTS §6b final, reading rule PLAN §5h (replicated iff pooled ≥ +5 pp vs both and seed-1 gain > 0 vs each), REPORT §0 / §1 / §5 → "Status: closed".
2. Rebuild the page (`scripts/guard/launch.sh v39_site 4G --env opman --wait -- env OMP_NUM_THREADS=1 PYTHONPATH=src python scripts/v39/site39.py`) and publish as a NEW artifact when no bdex unit runs: 245 MB > 64 MB per publish, so publish the page with the first ≤ 64 MB of files, then add the rest in further publishes to the same URL. Fill the URL / version into interesting_results/309/README.md.
3. Phase 3.8 page: republish with §5.15 (pending since Phase 3.8 close) when idle.
4. Gate D on LOCKED38 still awaits the user (do not run).
