# Phase 3.1 artifact videos (copies; sources stay under results/phase_3_1)

## Local playback correction — 2026-11-08

`mosaic_physical_grasps_20min.mp4` now plays at **1.0× original simulation speed**, retimed losslessly from the 0.6× export by multiplying timestamps by 0.6. Duration is approximately **18 min 41 s**; the filename is retained for existing links, not as a current duration claim. All encoded frames and outcomes are preserved. Separators are consequently 0.24 s, and synchronization holds are shortened by the same factor.

The previous 0.6× file is preserved as `mosaic_physical_grasps_20min_0.6x_backup.mp4`. The source under `results/phase_3_1/`, published artifact, JSON render specs, frozen mosaic, and individual panels remain historical 0.6× exports; their timings no longer match this corrected local physical mosaic. The table below describes those original exports. For the corrected local file, this note takes precedence over the old `speed: 0.6` render spec. Future rollout exports must use 1.0× per `CLAUDE.md`.

Artifact page: https://claude.ai/artifact/ScKGKjdpwQXsPhFKti1iXs (version noted per file below). Phase: physically grasped tools (slip / drop) vs frozen tool, grasp families seen / held-out; branch nov_5_contact_graph_2_13.

| file | page section | artifact version | source |
|---|---|---|---|
| grasp_atlas.png | 2. Grasp bank | v1 | results/phase_3_1/videos/grasp_atlas.png (scripts/v31/atlas31.py) |
| physical_grasp_integrity.mp4 | 1. Physical module and integrity gate | v7 (re-timed to 0.6× at 30 fps from the same frames) | results/phase_3_1/smoke/040_large_marker_transverse_0.030_0.00_physical.mp4 (scripts/v31/smoke31.py) |
| sametool_probe_base_clean.mp4 / _contacts.mp4 | 5. Same tool, six grasps (matched push probe, push away from the base) | v1 | results/phase_3_1/videos/ (scripts/v31/sametool31.py --mode probe --dir base; video31 grid) |
| sametool_probe_side_clean.mp4 / _contacts.mp4 | 5. Same tool, six grasps (push across the base direction) | v2 (re-rendered under half-speed transport) | results/phase_3_1/videos/ (--dir side) |
| sametool_mpc_clean.mp4 / _contacts.mp4 | 5. Same tool, six grasps: W31 + MPC from the same start and goal | v3 | results/phase_3_1/videos/ (scripts/v31/sametool31.py --mode mpc; video31 grid) |
| wm_tool_object_prediction.mp4 (+ .json window list) | 4. World model W31 | v2 | results/phase_3_1/videos/ (scripts/v31/wmclip31.py) |

| mosaic_physical_grasps_20min.mp4 | Overall rollouts, PHYSICAL grasp (opening section) | v5 (page shows 8 sequential 960-px parts; this file is the full 2610×1440 composite, 31.1 min, 20 matched slots) | results/phase_3_1/videos/ (scripts/v31/mosaic31.py pairing; video31 grid; spec mosaic_physical_grasps_20min.json) |
| mosaic_frozen_grasps_20min.mp4 | Overall rollouts, FROZEN tool (opening section) | v6 (same pair ids and slot timing as the physical mosaic) | results/phase_3_1/videos/ (spec mosaic_frozen_grasps_20min.json) |
| mosaic_manifest.json, mosaic_{physical,frozen}_grasps_20min.json | pairing manifest (every pair id per panel and slot, outcomes, episode lengths, pool sizes) and the two render specs | — | results/phase_3_1/videos/ |
| panels/panel_<condition>_<family>_<column>.mp4 (18 files) | full-resolution single panels of the two mosaics, same slots and timing | — (not on the page) | results/phase_3_1/videos/panels/ |
