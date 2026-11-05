# Phase 2.12 videos (copies)

Full-resolution copies of the videos on the Phase 2.12 page https://claude.ai/artifact/Tofb6DNBdeG2ci42Sfj3Xm (version 1793897215-26f1, published 2026-11-05 17:46 CET). The page serves downscaled copies from `artifacts/phase-2-12-h1-diagnosis/assets/`. Sources: `results/phase_2_12/videos/` (rendered by `scripts/v212/video212.py` from `results/phase_2_12/e1/<state>/traj_*.npz` and `results/phase_2_12/e2/<arm>/<tool>/<scene>/s1/ds/ticks_*.npz`; selection files `<video>.mp4.json`). Refresh with `scripts/v212/assets212.sh`.

All videos are kinematic replays of logged simulator states. E1: 0.6x real time, 2 x 3 (state card, source tool best tilt, same candidate with the new tool, atlas top tip pick, random, oracle). E2: 4x real time, uncut 4,000 charged ticks, 2 x 2 arms A / D / E / F, mode timeline under each panel.

| file | page section | content |
|---|---|---|
| e1_036_banana_none_p0.mp4 | Videos → Same state, two tools (E1) | state 036_banana_none_p0; realised: source tip, mapped slide, atlas_top none, random slide, oracle slide |
| e1_036_banana_none_p1.mp4 | Videos → Same state, two tools (E1) | state 036_banana_none_p1; realised: source slide, mapped slide, atlas_top none, random slide, oracle slide |
| e1_036_banana_none_p2.mp4 | Videos → Same state, two tools (E1) | state 036_banana_none_p2; realised: source slide, mapped slide, atlas_top slide, random slide, oracle tip |
| e1_036_banana_wall_p0.mp4 | Videos → Same state, two tools (E1) | state 036_banana_wall_p0; realised: source tip, mapped slide, atlas_top slide, random none, oracle no contact |
| e1_036_banana_wall_p1.mp4 | Videos → Same state, two tools (E1) | state 036_banana_wall_p1; realised: source slide, mapped slide, atlas_top slide, random slide, oracle slide |
| e1_036_banana_wall_p2.mp4 | Videos → Same state, two tools (E1) | state 036_banana_wall_p2; realised: source none, mapped none, atlas_top slide, random slide, oracle tip |
| e1_036_sponge_none_p0.mp4 | Videos → Same state, two tools (E1) | state 036_sponge_none_p0; realised: source tip, mapped tip, atlas_top slide, random slide, oracle tip |
| e1_036_sponge_none_p1.mp4 | Videos → Same state, two tools (E1) | state 036_sponge_none_p1; realised: source slide, mapped none, atlas_top none, random none, oracle tip |
| e1_036_sponge_none_p2.mp4 | Videos → Same state, two tools (E1) | state 036_sponge_none_p2; realised: source slide, mapped none, atlas_top slide, random slide, oracle none |
| e1_036_sponge_wall_p0.mp4 | Videos → Same state, two tools (E1) | state 036_sponge_wall_p0; realised: source pivot, mapped slide, atlas_top no contact, random slide, oracle tip |
| e1_036_sponge_wall_p1.mp4 | Videos → Same state, two tools (E1) | state 036_sponge_wall_p1; realised: source slide, mapped none, atlas_top fixture, random slide, oracle tip |
| e1_036_sponge_wall_p2.mp4 | Videos → Same state, two tools (E1) | state 036_sponge_wall_p2; realised: source none, mapped slide, atlas_top fixture, random slide, oracle none |
| e1_Wrigley_banana_none_p0.mp4 | Videos → Same state, two tools (E1) | state Wrigley_banana_none_p0; realised: source slide, mapped slide, atlas_top slide, random slide, oracle tip |
| e1_Wrigley_banana_none_p1.mp4 | Videos → Same state, two tools (E1) | state Wrigley_banana_none_p1; realised: source slide, mapped slide, atlas_top slide, random slide, oracle slide |
| e1_Wrigley_banana_none_p2.mp4 | Videos → Same state, two tools (E1) | state Wrigley_banana_none_p2; realised: source tip, atlas_top tip, random slide, oracle tip |
| e1_Wrigley_banana_wall_p0.mp4 | Videos → Same state, two tools (E1) | state Wrigley_banana_wall_p0; realised: source none, mapped none, atlas_top slide, random none, oracle none |
| e1_Wrigley_banana_wall_p1.mp4 | Videos → Same state, two tools (E1) | state Wrigley_banana_wall_p1; realised: source slide, mapped slide, atlas_top no contact, random slide, oracle slide |
| e1_Wrigley_banana_wall_p2.mp4 | Videos → Same state, two tools (E1) | state Wrigley_banana_wall_p2; realised: source tip, mapped tip, atlas_top tip, random tip, oracle tip |
| e1_Wrigley_sponge_none_p0.mp4 | Videos → Same state, two tools (E1) | state Wrigley_sponge_none_p0; realised: source slide, mapped slide, atlas_top slide, random none, oracle none |
| e1_Wrigley_sponge_none_p1.mp4 | Videos → Same state, two tools (E1) | state Wrigley_sponge_none_p1; realised: source slide, mapped slide, atlas_top slide, random slide, oracle slide |
| e1_Wrigley_sponge_none_p2.mp4 | Videos → Same state, two tools (E1) | state Wrigley_sponge_none_p2; realised: source tip, mapped tip, atlas_top no contact, random tip, oracle tip |
| e1_Wrigley_sponge_wall_p0.mp4 | Videos → Same state, two tools (E1) | state Wrigley_sponge_wall_p0; realised: source slide, mapped none, atlas_top none, random slide, oracle fixture |
| e1_Wrigley_sponge_wall_p1.mp4 | Videos → Same state, two tools (E1) | state Wrigley_sponge_wall_p1; realised: source slide, mapped slide, atlas_top slide, random none, oracle tip |
| e1_Wrigley_sponge_wall_p2.mp4 | Videos → Same state, two tools (E1) | state Wrigley_sponge_wall_p2; realised: source tip, mapped none, atlas_top tip, random tip, oracle tip |
| e2_banana_flat_nofix_s1.mp4 | Videos → Full play (E2) | banana flat nofix, seed 1, arms A/D/E/F |
| e2_banana_pivot_wall_s1.mp4 | Videos → Full play (E2) | banana pivot wall, seed 1, arms A/D/E/F |
| e2_sponge_flat_nofix_s1.mp4 | Videos → Full play (E2) | sponge flat nofix, seed 1, arms A/D/E/F |
| e2_sponge_pivot_wall_s1.mp4 | Videos → Full play (E2) | sponge pivot wall, seed 1, arms A/D/E/F |
