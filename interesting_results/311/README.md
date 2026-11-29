# Phase 3.11 — video copies (full resolution)

Updated 2026-11-18 18:16 CET. Copies (not moves) of the Phase 3.11 videos; the page is rebuilt from results/phase_3_11/ by `scripts/v311/site311.py`.
Page: https://claude.ai/artifact/2z5znFNjWY82UkNno7fXf8 (version 3, 2026-11-18 18:15; ledger docs/cross_effector_wm_3_11/ARTIFACT_URLS_311.json; private until shared).
Every video is a kinematic replay of logged, counted executions at 1.0× simulation speed (10 control ticks per second, 30 fps), with 0.4 s of white between episodes; curated qualitative evidence, never a rate.

| file | page section | content | source |
|---|---|---|---|
| mosaic/mosaic.mp4 (2670×1440, 575.3 s, CRF 20) + mosaic.jpg, plan.json, mosaic_manifest.json, panel_order.txt | Overall qualitative results (all of it, as 11 stream-copied parts media/mos311_p0–p10.mp4) | 3 × 3 mosaic of Ours (H-G2, ours311) on FINAL311: rows in-domain / unseen instance / unseen category (3 panels each); per panel 8 successes then 4 failures, 108 distinct counted episodes; synchronised slots (max 600 ticks shown), early finishers hold their last frame | scripts/v311/mkvid311.sh plan mosaic → scripts/v36/mosaic36.py → scripts/v311/video311.py → mkvid311.sh stack (results/phase_3_11/videos/mos311) |
| mosaic/panels/panel_0–8.mp4 (890×480 each) + panel_*.json | (not on the page separately) | the nine panels at native resolution | same |
| overview/compare.mp4 (2670×960, 229.1 s) + compare.json, plan.json | Overall qualitative results (2 parts) | 2 × 3 overview of Ours on FINAL311: columns reorientation / reposition / repose; top clean, bottom with simulated tool–object (orange) and fixture–object (green) forces; per column 4 successes then 2 failures | mkvid311.sh plan overview → stack (results/phase_3_11/videos/ov311) |
| compare/compare.mp4 (1780×480, 529.5 s) + compare.json, plan.json | Final panel → Ours vs flat planner (2 parts) | the same frozen scenes under Ours (left) and Flat-G2 (right): only flat succeeds / only Ours / both / neither, three each; paired set 389 scenes, Ours-only 40, flat-only 37 | mkvid311.sh plan compare → stack (results/phase_3_11/videos/cmp311) |
| play/play_grid_C26_1500.mp4 (2520×1440, 220 s) | Play collection (3 parts) | four collectors (U, P, G1, G2) on context C26 (held peach, nine-hole peg-test board, wall), each to ≈ 1,500 played ticks, tiled 2 × 2 | scripts/v311/playgrid311.sh → results/phase_3_11/videos/play/ |
| play/play_{U,P,G1,G2}_C26_1500.mp4 (+ .json counts) | (not on the page separately) | the four quadrants at native 1260×720 | scripts/v311/playvid311.py |
| wm/wm_G2_n2.mp4 (2010×420, 88 s) + .json | Learned dynamics | 10 held-out support-change segments: simulator vs L1 (l1_G2_s0) imagined rollout vs L2 (l2_G2_s0h) settled keyframe | scripts/v311/wmvid311.py → results/phase_3_11/videos/wm/ |
| edge/edgeflip_examples.mp4 (+ .json) | Table-edge flip | edge flip v5.1 direct executions (pudding box with fork: f1 → f0; cracker box with racquetball: lift stalls) | scripts/v311/edgelog311.py + vid311.py → results/phase_3_11/videos/edge/ |
| routes/route_v1_multitip.mp4 | Coverage gate | first verified multi-transition route (ink-cartridge pack, three direction-diverse pivots, SMOKE311 v1 pool) | routelog311.py + vid311.py |

Not produced: graph-growth animation of the macro graph (the play grid shows the visited configurations instead); verified SMOKE311B route gallery.
