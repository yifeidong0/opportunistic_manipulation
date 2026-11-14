# Phase 3.9 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-14 02:16 CET. Status: **running — q39_main2 (10 workers): P39 play DONE; grasp capability (20 tools) → DEV39 ours38b_s / ours36 → H1 variants → TRAIN39 → grasp tiles → physics-probe manifest; p39_after (GPU chain) running; watchers queue hyb39_gopt and hyb39_m39 jobs when their inputs exist.**

## What exists
- Instructions: CLAUDE_INSTRUCTIONS_39.md (user, 00:30). Plan: PLAN_39.md (hypotheses H1–H4, written before any run).
- Domain randomization: src/opportunistic_play/phase39/dr39.py (ranges in PLAN §2); wired into scripts/v38/eval38.py and scripts/v36/eval36.py through the trial field `phys` (simulator randomized; planners get the nominal object). Env vars OPLAY_MANIFEST, OPLAY_CATALOG select FULL39 and CATALOG_39.
- Grasp bank: docs/cross_effector_wm_3_9/CATALOG_39.json (scripts/v39/catalog39.py): 233 grasps on the 20 core tools (CATALOG_35 inside unchanged).
- Benchmark: MANIFEST_39_full.json (scripts/v39/manifest39.py): 521 trials; DEV39_ids.txt (180), LOCKED39_ids.txt (341, untouched).
- Play: scripts/v39/play39.py (wrapper of play38 arm F + G39 + per-context scale + per-scene DR); contexts PLAY_CONTEXTS_39.json (93); jobs/p39_play.txt.
- Fixes: train38_l1 --nfix 1 (fixture yaw in training), seg38 / FeatWM accept asset@s<scale> names.

## Resume (each command skips finished outputs)
```
scripts/guard/launch.sh q39_main2 1G -- python scripts/guard/queue.py jobs/q39_main.txt --parallel 10 --min-free-gb 14   # play, capability, DEV39 runs
scripts/guard/launch.sh p39_after 10G -- bash scripts/v39/after_P39.sh                                                  # after all p39p_ jobs are in jobs/q39_main.txt.done
```
Evaluation on FULL39: prefix every eval38 command with `OPLAY_MANIFEST=docs/cross_effector_wm_3_9/MANIFEST_39_full.json OPLAY_CATALOG=docs/cross_effector_wm_3_9/CATALOG_39.json`.

## Decisions so far
- H1 (ranking): D2 (RESULTS_38 §5.15) → shortlist is the largest loss; deployable tests hyb39_top99 (L1 over all candidates) and hyb39_sig10 (spread threshold 1.0) on DEV39 (CONTROLLERS_39.json). A learned recalibration of the learned scores was checked offline and does not help (MAE 11.2 vs 11.3), so no ranker is trained on those features.

## Next
1. When DEV39 baselines + H1 variants are in: cmp38-style paired tables (scripts/v38/cmp38.py needs a FULL39 manifest option, or a 3.9 comparison script).
2. After graspcap: choose per-tool grasp (GRASP_OPT_39.json) → controller with grasp_policy opt39 on DEV39 (H2).
3. After after_P39.sh: controller with l1_39 / l2_39all_s0 (H3, l2_root results/phase_3_8/models).
4. Combine the kept changes → ours39; LOCKED39 final (ours39, ours38b_s, ours36); videos; page.
