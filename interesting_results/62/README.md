# Phase 6.2 videos (workstation copies)

| File | What | Source |
|---|---|---|
| wm_error_O62_s0.mp4 | World-model prediction error of the main OMO-WM (E1.1 s0, O62_s0; best val 0.1744 at 72k): render-only replay of 1 200 held-out validation transitions (sha256(cell\|task\|root) % 32 == 7, never trained on; face change / other motion / refinement, 400 each, round-robin), blue wireframe = the model's most likely settled pose (mode of 8 DDIM samples), sidebar = predicted vs simulated orientation, measured rotation / COM error after the last tick. 2 x 2 mosaic, 1880 x 960, **2x real time (accelerated, labelled; user 12-01 14:50 allowed acceleration)**, 0.4 s white separators, 10 min, x264 CRF 20 | results/phase_6_2/videos/wm_error_O62_s0.mp4; panels results/phase_6_2/videos/wm/panel{0..3}.mp4; scripts/v61/wmvid61.py (WMVID_OUT=results/phase_6_2/videos/wm), selection results/phase_6_2/videos/wm/selection.json |
| wm_error_O62_s0_panel{0..3}.mp4 | the four full-resolution panels (940 x 480 each) | as above |

Not yet on an artifact page. Commit of the renderer: e57a6b27 (+ stack without the xstack fill option, which this ffmpeg lacks).

## MPC rollouts of ours (curated, 12-01 16:45)

| File | What | Source |
|---|---|---|
| E16h1_O62_s0_50trials.mp4 | 50 counted TEST62 rollouts of ours (main OMO-WM O62_s0 + Phase 6.1 Ours controller, H = 1, 48 decisions; run E16h1_O62_s0): 10 per split in the order in-domain, unseen combination, held-out physics, OOD tool, OOD object; in each split 8 successes then 2 failures, chosen to differ in object, tool and task (scripts/v62/vidsel62.py, deterministic). **Curated qualitative evidence, not a success-rate estimate** (rates: docs/cross_effector_wm_6_2/RESULTS_62.md). Render-only replay of the logged per-tick states (no re-simulation), **1.8x real time (accelerated, labelled; user 12-01 17:05)** (18 fps, one frame per 0.1 s tick, no simulated tick dropped; the earlier 1.0x render is kept in x1.0/), 0.4 s white separators, goal ghost / marker for position-scored goals, sidebar goal vs current orientation, split, tool, object, fixture, task, decision, primitive, measured outcome; 940 x 480; 18.7 min | results/phase_6_2/videos/mpc/; selections results/phase_6_2/videos/mpc/E16h1_O62_s0_<split>.json; scripts/v61/mpcvid61.py reel (MPCVID_FPS=18 MPCVID_STRIDE=1) |
| E16h1_O62_s0_<split>.mp4 | the five per-split parts (3-4.5 min each) | as above |
