# Phase 3.9 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-14 16:47 CET. Status: **closed — all results final. H4 met on seed 0 (LOCKED39: ours39 250 / 341 vs ours38b_s 231 and ours36 230, both p 0.009; RESULTS §6); the pre-registered seed-1 replication did not reach the bar (seed 1: 237 vs 231 / 232; two seeds +3.7 pp over each baseline, p 0.013 / 0.020, trial-clustered p 0.031 / 0.034; RESULTS §6b). ours36 DEV39 reference 123 / 180 (level with ours39's configuration; RESULTS §5.4). No job running. Page: https://claude.ai/artifact/4BD7q2GJXd5Q5CtnEHaSGH (v5, 14:54; ARTIFACT_URLS_39.json); video copies in interesting_results/309. Disk: 17 GB free.**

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
- Seed-1 replication (PLAN §5h, FINAL; RESULTS §6b): ours39 237, ours38b_s 231, ours36 232 of 341; two seeds 487 vs 462 / 462 of 682 (+3.7 pp each) → not replicated at the +5 pp bar; gain holds in reposition goals and training-split tools; face goals and test-split tools level. Analysis: `python scripts/v39/pool39.py --json results/phase_3_9/analysis/pool39_locked39.json` (per seed, pooled, strata, valid-under-both, trial-clustered test); `bash scripts/v39/cmp39.sh locked39_s1 <b> ours39`.

## Resume (each command skips finished outputs)
```
scripts/guard/launch.sh q39_main6 1G -- python scripts/guard/queue.py jobs/q39_main.txt --parallel 10 --min-free-gb 14
scripts/guard/launch.sh q39_s1c 1G -- python scripts/guard/queue.py jobs/q39_s1.txt --parallel 10 --min-free-gb 14     # seed-1 LOCKED39 (regenerate missing jobs: jobs39.py --set locked39 --seed 1)
scripts/guard/launch.sh q39_vid3 1G -- python scripts/guard/queue.py jobs/p36v_cmp39_final.txt --parallel 4 --min-free-gb 14  # then VD=results/phase_3_9/videos/cmp39_final bash scripts/v36/stack36.sh
bash scripts/v39/cmp39.sh dev39 ours38b_s <ctrl>      # paired table → results/phase_3_9/analysis/cmp_ours38b_s_<ctrl>_dev39.json
python scripts/v39/jobs39.py --set dev39|locked39 --ctrls <ctrl> --chunk 3 >> jobs/q39_main.txt   # jobs for missing records only
```
Evaluation on FULL39: prefix every eval38 command with `OPLAY_MANIFEST=docs/cross_effector_wm_3_9/MANIFEST_39_full.json OPLAY_CATALOG=docs/cross_effector_wm_3_9/CATALOG_39.json`.

## Geometry erratum (2026-11-14 15:10, user)
Target objects collided as one convex hull in every run since 2026-10-29, and scaled objects rendered as a flat orange hull (RESULTS §7). Fixed: src/opportunistic_play/objdecomp.py + cube_scene `object_collision` ("decomp" default; "hull" reproduces old records; jobs39 --geom). Decompositions of the 36 benchmark objects cached in results/object_decomp (rebuild: `python -c "from opportunistic_play.objdecomp import object_parts; object_parts('<asset>')"`, CoACD needs up to 10 GB for figures). Sensitivity FINAL (16:32, RESULTS §7; results/phase_3_9/analysis/geomcmp39.json): DEV39 with the decomposition, seed 0, no retraining — hyb39_gopt 123 / 180 (hull 125), ours38b_s 111 (hull 109); grasp gain 123 vs 111 (19 / 7, p 0.029; hull 125 vs 109, 24 / 8, p 0.007). The geometry flips 12–16 % of single outcomes, as often as a reseed (12–13.5 % on LOCKED39). Re-run: `python scripts/v39/jobs39.py --set dev39 --ctrls hyb39_gopt ours38b_s --geom decomp` → queue (only missing records), then `python3 scripts/v39/geomcmp39.py --json results/phase_3_9/analysis/geomcmp39.json`.
Video FINAL (16:45): results/phase_3_9/videos/geom39/compare.mp4 (copy in interesting_results/309/videos/geom39), 12 DEV39 trials of strongly concave objects, hyb39_gopt, hull (left, labelled pre-fix) vs decomposition (right), 571.4 s = 5,666 ticks at 1.0× + 12 × 0.4 s white; frames checked (textured objects, scan-wireframe goal ghost, textured goal / now views, geometry line). Rebuild: `python scripts/v39/plans39.py geom geom39 hyb39_gopt` → `scripts/v36/mosaic36.py --plan results/phase_3_9/videos/geom39/plan.json` → rewrite jobs/p36v_geom39.txt lines to `OMP_NUM_THREADS=1 python scripts/v39/video39.py` with OPLAY_CATALOG (as committed) → `scripts/guard/launch.sh q_geomvid2 1G -- python scripts/guard/queue.py jobs/p36v_geom39.txt --parallel 4 --min-free-gb 14` → `VD=results/phase_3_9/videos/geom39 bash scripts/v36/stack36.sh`.
Awaiting the user: (a) re-run LOCKED39 under the decomposition, and/or (b) start the next phase with play data and models rebuilt under the corrected geometry; then re-render the page videos (they show orange hulls) and republish with the erratum. Sidebar goal / now thumbnails are now drawn from the textured scan (src/opportunistic_play/reporting/scanthumb.py, video36; commit 2df08a97).

## Next (decision order)
1. Page published: https://claude.ai/artifact/4BD7q2GJXd5Q5CtnEHaSGH (v5, 14:54, five uploads of ≤ 60 MB; 65 files). Rebuild: `scripts/guard/launch.sh v39_site 4G --env opman --wait -- env OMP_NUM_THREADS=1 PYTHONPATH=src python scripts/v39/site39.py`; republish the html to the same URL (assets unchanged unless videos change).
2. Phase 3.8 page republished with §5.15 (D2): https://claude.ai/artifact/J2KtTQKHiYzZVdW2b545Ve v7 (html only, assets unchanged).
3. Gate D on LOCKED38 still awaits the user (do not run).
4. Next phase candidates (REPORT §4): a capability predictor from tool geometry (no simulator rollouts per new tool); per-family / per-fixture grasp choice; a learned route ranker trained on simulator-labelled candidate sets (face-change goals); a workspace-aware anchor objective for lost objects. Any new generalization claim needs a new untouched set (LOCKED39 is previously evaluated on two seeds).
