# Phase 3.12 — artifact videos and figures (copies; sources stay under results/phase_3_12/)

Phase 3.12: one interaction DiT as world model and planner, narrowed to a diagnosis on 2026-11-23 (Gate B offline comparison + 120-scene DiT-MPC smoke). Artifact URL: https://claude.ai/artifact/7Ywf2tripjtJXN8SwFFiEm (private, version 1, published 2026-11-23 21:22). Page builder: scripts/v312/site312.py.

| file | page section | source | content |
|---|---|---|---|
| wmdit.mp4 (+ wmdit.json) | Qualitative: measured future beside the ensemble and DiT samples | results/phase_3_12/videos/wmdit.mp4 | 10 held-out Phase 3.11 play segments with a support-face change; six panels (recorded simulator, ensemble L1 open loop, DiT samples 1–4), sidebar; 1780×720, 30 fps, 75 s, 1.0× |
| train_curve_dit_s0.png | Offline gate (training) | results/phase_3_12/analysis/train_curve_dit_s0.png | training loss per mask kind and the held-out validation series of the primary DiT |
| compare.mp4 (+ compare.json; compare_slots/slot_000..005.mp4 are the per-scene parts) | Same scenes, Anchor-MPC and DiT-MPC | results/phase_3_12/videos/cmp/compare.mp4 | six hash-selected quarter scenes, two synchronized columns (Anchor-MPC left, DiT-MPC right), sidebar with goal / current views, remaining error, simulated contact forces and measured outcome; 1780×480, 30 fps, 275 s, 1.0×, 0.4 s white separators, early column frozen on its last frame |
