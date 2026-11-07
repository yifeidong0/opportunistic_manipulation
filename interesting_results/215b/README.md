# Phase 2.15b artifact videos (copied 2026-11-07 19:14 CET)

Artifact: https://claude.ai/artifact/PiftGSXPWAVSL3j3LULBS2 (version 6). Source directory: `results/phase_2_15b/videos/`. Files are copies; the page is rebuilt by `scripts/v215b/page215b.py`. `mosaic_panels/` holds the 74 individual world-model-vs-simulator clips (full resolution) (none in 2.15b); `mosaic_slots/` the 8 synchronised 3×3 slots (full resolution, 2550×1440) behind `mosaic_ours215c_pom215.mp4` (slim style: category names, trial id with held-out tags, goal type, measured status, tick; thin simulated-force arrows).

| file | page section | source path | note |
|---|---|---|---|
| test_slim.mp4 | Part A — slim style test | results/phase_2_15b/videos/test_slim.mp4 | as published |
| mosaic_ours215c_pom215.mp4 | Part C — 3x3 rollout mosaic (slim style) | results/phase_2_15b/videos/mosaic_ours215c_pom215_web.mp4 | web copy mosaic_ours215c_pom215_web.mp4 |
| mosaic_ours215c_pom215.jpg | Part C — 3x3 rollout mosaic (slim style) | results/phase_2_15b/videos/mosaic_ours215c_pom215.jpg | as published |

Revision (user request, 2026-11-07 19:45): `mosaic_ours215c_pom215.mp4` is now the **real-time (1×)** version with 14 synchronised slots (≈ 10.4 min + 0.4 s white between slots; source `results/phase_2_15b/videos/mosaic_ours215c_pom215_1x.mp4`, spec `mosaic_ours215c_pom215_1x.json`): every panel shows all of its own successes (those finished within 600 ticks, by trial id) and then its failures (first 200 ticks), the slot count 14 being chosen for ≈ 10 min (the smallest panel, repose × all-held-out, holds 7 successes + 16 failures, so from slot 8 on it shows failures while larger panels still show successes). `mosaic_slots/` holds its 14 full-resolution slots. The earlier 0.6× / 8-slot version (6 successes + 2 failures per panel) is kept as `mosaic_ours215c_pom215_0p6x_8slots.*` with its slots in `mosaic_slots_0p6x_8slots/`.
