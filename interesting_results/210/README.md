# Phase 2.10 page videos (copy)

Copied 2026-11-04 from the published page https://claude.ai/artifact/6wGyfn5DYTpQwfpTbB7GXx
(version 1793788199-1898; local source `artifacts/cross-effector-wm-2-10/assets`, which stays in place so the page can be rebuilt). sha256 of every
top-level file matches the published file. Full-resolution mosaic panels from `results/oplay210/clips/mosaic_<ctrl>/`.
Report: `docs/cross_effector_wm_2_10/PHASE_2_10_RESULTS.md`. All videos are simulation (ManiSkill 3, xArm7 holding a rigid object as a tool), exact
kinematic replays of counted trials on the frozen official benchmark (v1, 300 ticks); the goal position is a blue ring rendered in the scene.

| File | Page section |
|---|---|
| mosaic_ours.mp4 | Overall: 3x3 mosaic of ours (frozen), rows = task (reorientation, reposition, repose), columns = training / unseen object or tool / unseen object + tool + fixture layout; curated 15 successes then 5 failures per panel (not a success rate) |
| mosaic_base29.mp4 | Overall: same for the baseline (Phase 2.9 controller + goal interface) |
| panels_ours/, panels_base29/ panel_0..8.mp4 | The nine mosaic panels at full resolution |
| panel_2x3.mp4 | One trial per task, clean (top) and with simulated contact forces and force timeline (bottom) |
| pairs_reorientation.mp4, pairs_reposition.mp4, pairs_repose.mp4 | Ours and the baseline on the same trials, goal/current orientation sidebar |
| fixpairs.mp4 | Same trial with and without its fixtures |
| abl_planner.mp4, abl_wm.mp4 | Ablations on development trials: without the planner change; earlier world model c3 |
| mpc_ours.mp4, mpc_base29.mp4 | The planner at work: proposals coloured by predicted cost, chosen path, predicted end pose, goal error |
| wm_a.mp4, wm_c5w.mp4 | World model prediction vs simulator (Phase 2.8 model a; Phase 2.10 c5w) |
| play.mp4 | Goal-free play of the exploration arms with the wrench |

Superseded versions with the old drawn-on goal disc: `results/oplay210/clips_archive/overlay_2026-11-04/`.
