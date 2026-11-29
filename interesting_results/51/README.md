# Phase 5.1 — videos, figures and tables (copies; rebuildable from results/phase_5_1)

Created 2026-11-24 19:43. Page: https://claude.ai/artifact/X2VQRma5pXkYMzahxCr33G (private, version 4 = final, published 2026-11-24 20:15). Documents: docs/cross_effector_wm_5_1/{REPORT_51, RESULTS_51, RUN_LOG_51, HANDOFF_51}.md.

| file | page section | what it shows | source |
|---|---|---|---|
| all_Ours51.mp4, all_Cov51.mp4, all_Conn51.mp4, all_U51.mp4, all_G0c51.mp4, all_GR51.mp4, all_M51.mp4 | §3 all rollouts | EVERY executed transition of the three confirmation seeds of one collector, replayed from the recorded shards at 8×; white flash at every reset / restore; sidebar with charged ticks, transition index, source origin / bucket, primitive, executor phase, contact pattern and transition count, motion since the rollout start, outcome, new-cell / root-reachable flags. | scripts/v51/allvid51.py on results/phase_5_1/runs/confirm/<arm>_s{0,1,2} |
| growth_Ours51_s0.mp4, growth_U51_s0.mp4 | §4 graph growth | 1.0× rollout (left) synchronised with the common UMAP map (right): node added when a state is accepted, edge after the rollout completes, resets as white flashes (never edges), root-reachable set recoloured as it grows. | scripts/v51/vid51.py with analysis/confirm/figs/embedding.npz |
| dupreel.mp4 | §6 duplicate audit | Phase 5 matched-sibling groups flagged by the repetition audit replayed 2 × 2 side by side, then proposals skipped by the persistent cache (Ours51 seed 0) with their executed neighbours. | scripts/v51/dupreel51.py |
| figs/ | §5 | curves (coverage / connected coverage vs charged ticks), connectivity panels, UMAP panels (support, contact, stable, origin), PCA reference, heatmaps, histograms; viz.json (distortion audit). | scripts/v51/viz51.py |
| stats.md, table.md, undiscovered.json, replay_*.json | §5–6 | confirmation statistics (3 seeds), per-run table, undiscovered / disconnected partitions, continuous route replays. | scripts/v51/{metrics51, stats51, replay51}.py |
| freeze51.json, repairs51.json, audit51_phase5.json, prims51.json | §7 | frozen definitions and budgets, registered repairs, Phase 5 repetition audit, primitive smoke validation. | results/phase_5_1/registry |

All videos are at the native render resolution (950 × 480 or 1160 × 480, x264 CRF 23); the page splits long ones into ≤ 14 MB parts by stream copy.
