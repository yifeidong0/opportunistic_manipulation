# Phase 3.10 artifact index (updated 2026-11-17 05:53 CET)

Phase 3.10 = corrected object geometry (every target collides as its convex decomposition, rendered from its textured scan), counterfactual route candidate sets and macro-model fine-tuning, evaluated against the frozen Phase 3.9 controller; overnight (2026-11-16/17) post-hoc improvement round and a new table-edge flipping primitive. Authoritative documents: docs/cross_effector_wm_3_10/ (RESULTS_310 §0–§18, HANDOFF_310, RUN_LOG_310, METHOD_310, paper/). Page: https://claude.ai/artifact/ELeaxndnzGYUF1U9SD28j6 (version 16; ledger docs/cross_effector_wm_3_10/ARTIFACT_URLS_310.json).

`videos/` is a symbolic link to results/phase_3_10/videos (full-length, full-resolution sources; not duplicated). All rollouts play at 1.0× simulation speed (10 control ticks per second, 3 frames per tick at 30 fps), with 0.4 s white between episodes.

| file | page section | source script | duration, resolution | content rule |
|---|---|---|---|---|
| videos/mos310/mosaic.mp4 (+ panels/, plan.json, mosaic.json) | Overall qualitative results (page: 4 min success excerpt + 2 min failure excerpt) | scripts/v310/plans310.py mosaic_t → scripts/v36/mosaic36.py → scripts/v310/video310.py → mkvid310.sh stack | 1808.3 s = 30.1 min (20.1 min successes, then 10.1 min failures); 2670 × 1440, CRF 20 | 3 × 3, anchor310 (frozen configuration): panels 1–6 in-domain (training-split object and tool), 7–9 OOD (test-split object or tool); 342 distinct counted episodes from dev, dev_s1–s5 (video-only seeds of training-split dev trials), smoke, spare, hold, hold_s1; a start appears at most once per panel; curated, not a rate |
| videos/ov310/compare.mp4 | Overall qualitative results | plans310 overview → video310 | 219.3 s; 2670 × 960 | 2 × 3: reorientation / reposition / repose; top clean, bottom contact-annotated |
| videos/cmp310/compare.mp4 | Development results → same trials (page: first 13.8 min) | plans310 compare → video310 | 2063.3 s = 34.4 min; 1780 × 960 | 36 development face-change trials, each under anchor / flat / simulator oracle / ours (2 × 2) |
| videos/wm310/wm310.mp4, wm310_b.mp4 (+ .json) | World model versus simulator | scripts/v310/wmvid310.py (arm drawn by IK at the predicted gripper pose, corrected 2026-11-17) | 737.0 s + 623.8 s; 2000 × 460 | 129 + 100 unseen corrected-geometry play segments; superseded/ and superseded_armrest/ hold the earlier versions (not published) |
| videos/play/*.mp4 | Play under corrected geometry | scripts/v310/playvid310.py | 5 × ≈ 400 s (33.6 min); 1260 × 720 | one context each; replay of recorded play |
| videos/edge310/edge_v1_examples.mp4 (+ .json) | Table-edge flipping | scripts/v310/edgevid310.py on results/phase_3_10/edge/ef_v1 | 139.8 s; 1320 × 720 | scripted edge flip v1: 6 face changes, 2 falls, 2 no-flip (curated; batch: 17 / 102 face changes, 6 falls) |
| videos/edge310/edge_smoke.mp4 | (not on the page) | edgevid310.py | 62.4 s | first smoke runs of the edge flip |
| videos/cmp310/superseded_*/, videos/ov310/superseded_*/ | (not on the page) | | | earlier renders without / with a truncated remaining-error line |
