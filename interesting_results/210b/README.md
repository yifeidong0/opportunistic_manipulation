# Phase 2.10b page videos (copy)

Copied 2026-11-05 from the page https://claude.ai/artifact/BpqkyYjw62bPefqKMDDkNC (local source `artifacts/cross-effector-wm-2-10b/assets`, which stays in place so the page can be rebuilt; full-resolution originals from `results/oplay210b/videos/`). Report: `docs/cross_effector_wm_2_11/PHASE_2_10B_RESULTS.md`. Simulation only (ManiSkill 3, xArm7 holding a rigid object as the tool). Every clip is an exact kinematic replay of a counted trial record at 0.6x real time (30 fps, 5 frames per control tick); goal position = blue ring rendered in the scene, goal orientation = green wireframe of the object at the goal pose; right-hand sidebar with goal / current orientation views, SO(3) geodesic and planar errors, status, task, object / tool / fixture status, trial id and eval seed; white 0.4 s between episodes; multi-panel videos are time-synchronised (an episode that ends earlier holds its last frame). Selection rules: `scripts/v210b/make_videos210b.py` (declared before the official run). Curated qualitative evidence, never a success rate.

| File (top level = full resolution; `page_assets/` = compressed page copies + posters) | Content |
|---|---|
| mosaic_force_c10b_m0.mp4 | Overall 3x3 of the frozen controller with simulated contact forces (bold labelled arrows: tool on object orange, fixture on object green; force timelines) — first on the page |
| overview_2x3.mp4 | One official trial per family (reorientation / reposition / repose), clean (top) and with simulated contact forces (bottom: tool on object orange, fixture on object green, force timeline) |
| mosaic_c10b_m0.mp4 | Overall 3x3 of the frozen controller on official trials: rows task family, columns in-domain / one held-out axis / all held out; 6 successes (finished by tick 400) then 2 failures (first 200 ticks) per panel, no blank panels |
| mosaic_ours210.mp4 | Same for the Phase 2.10 controller (baseline) |
| pairs_reorientation / pairs_reposition / pairs_repose.mp4 | Ours (left) and the baseline (right) on the same official trials |
| fixture_pairs.mp4 | Same development trial with and without its fixture |
| h1_pairs.mp4 | New held tool: transfer-guided vs uniform play, same trial |
| *_slots/slot_NNN.mp4 | The synchronised slots (episodes) of each mosaic, one file each |

Revisions 2026-11-05 (user review): no goal outline in the scene for position-free goals (reorientation; sidebar only); bold labelled force arrows; mosaics 6 + 2 per panel without blank panels. Earlier versions: `superseded_ghost_on_orientation_only/` and `results/oplay210b/videos_superseded_*`.
