# Phase 3.9 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-14 00:55 CET. Status: **setup — DR plumbing, G39 grasp bank and FULL39 frozen; play P39 queued after Phase 3.8 D2 finishes.**

## What exists
- Instructions: CLAUDE_INSTRUCTIONS_39.md (user, 00:30). Plan: PLAN_39.md (hypotheses H1–H4, written before any run).
- Domain randomization: src/opportunistic_play/phase39/dr39.py (ranges in PLAN §2); wired into scripts/v38/eval38.py and scripts/v36/eval36.py through the trial field `phys` (simulator randomized; planners get the nominal object). Env vars OPLAY_MANIFEST, OPLAY_CATALOG select FULL39 and CATALOG_39.
- Grasp bank: docs/cross_effector_wm_3_9/CATALOG_39.json (scripts/v39/catalog39.py): 233 grasps on the 20 core tools (CATALOG_35 inside unchanged).
- Benchmark: MANIFEST_39_full.json (scripts/v39/manifest39.py): 521 trials; DEV39_ids.txt (180), LOCKED39_ids.txt (341, untouched).
- Play: scripts/v39/play39.py (wrapper of play38 arm F + G39 + per-context scale + per-scene DR); contexts PLAY_CONTEXTS_39.json (93); jobs/p39_play.txt.
- Fixes: train38_l1 --nfix 1 (fixture yaw in training), seg38 / FeatWM accept asset@s<scale> names.

## Resume (each command skips finished outputs)
```
scripts/guard/launch.sh q39_play 1G -- python scripts/guard/queue.py jobs/p39_play.txt --parallel 10 --min-free-gb 14
```
Evaluation on FULL39: prefix every eval38 command with `OPLAY_MANIFEST=docs/cross_effector_wm_3_9/MANIFEST_39_full.json OPLAY_CATALOG=docs/cross_effector_wm_3_9/CATALOG_39.json`.

## Next
1. Phase 3.8 D2 analysis (scripts/v38/d2_38.py) → RESULTS_38 §5.15; it decides the H1 ranking fix.
2. Launch P39 play (10 workers), then L1 (--nfix 1) and L2 retrain on all + P39 (GPU), DEV39 baselines (ours36, ours38b), grasp capability, ranking fix.
