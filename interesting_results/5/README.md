# Phase 5 — artifact videos and tables (copy; the page stays rebuildable from results/phase_5)

Page: https://claude.ai/artifact/YMXwvgxeSNqZepLK5iFaDA (private; version 2 = final, published 2026-11-24 17:40; built by `scripts/v5/site5.py` from results/phase_5/artifact). Documents: docs/cross_effector_wm_5/{RESULTS_5, DECISIONS_5, RUN_LOG_5, HANDOFF_5, REPORT_5 (Chinese)}.md.

| file | page section | what it shows | source |
|---|---|---|---|
| concat_dit5.mp4 (18 MB, 324 s) | §3 overall qualitative results | Ours — DiT world model + goal-cost MPC: all 16 counted trials of the logged video panel (goal-aware pool, roots 0–15), successes first then failures; sidebar with goal / remaining error / decision / forces; goal ghost + COM marker in scene; 1.0×; 0.4 s white separators. Video-panel outcome 3 / 16 (8 / 16 trials identical to the original goal-aware panel; DiT sampling reseeded per root). | results/phase_5/videos/concat_dit5.mp4 ← scripts/v5/vid5.py on results/phase_5/5.29/B_goal_vid/dit5 (spec results/phase_5/videos/spec_concat_dit5.json) |
| concat_ens5.mp4 (20 MB, 362 s) | §3 | Baseline — fresh ensemble MLP + goal-cost MPC, same 16 trials (0 / 16; 16 / 16 identical to the original panel). | …/B_goal_vid/ens5 |
| concat_sim.mp4 (18 MB, 342 s) | §3 | Privileged simulator selector (diagnostic upper bound), same 16 trials (7 / 16; 16 / 16 identical). | …/B_goal_vid/sim |
| concat_random.mp4 (18 MB, 343 s) | §3 | Baseline — random choice among the same candidates (0 / 16; 16 / 16 identical). | …/B_goal_vid/random |
| same_slim.mp4 (13 MB, 218 s) | §6.5 ours and the baselines on the same trials | 2 × 2 same-trial grid (random | ensemble / DiT | privileged), clean style, 8 roots (first 3 DiT successes, then 5 failures), synchronised ticks, freeze + white separator. | spec_same_slim.json |
| same_slimforce.mp4 (11 MB, 162 s) | §6.5 | Same grid, contact-annotated (tool→object orange, step→object green simulated normal forces), 6 roots (2 successes, 4 failures). | spec_same_slimforce.json |
| wm5_B.mp4 (3 MB, 41 s) | §4 world model versus simulator | Simulator (recorded) vs fresh ensemble mean vs four DiT samples on 8 sealed confirmation chunks of the box (2 per family group yawarc / tpivot / hpivot / push; hash order); manifest wm5_B.json. | scripts/v5/wmvid5.py |
| play5_B.mp4 (33 MB, 672 s, 8×) | not on the page (user request 2026-11-24 17:02) | Every recorded play episode of the box (9 collections, 29 roots, 1,281 episodes, 50,989 ticks) replayed at 8×; sidebar: collection, root, global / per-collection episode index, decision / branch / reset, primitive, executor phase, contact pattern and transition count, motion since episode start (translation, rotation, yaw, speed), support-face change, endpoint; manifest play5_B.json. | scripts/v5/playvid5.py |
| play5_H.mp4 (36 MB, 751 s, 8×) | not on the page | Same for the container (6 collections, 39 roots, 1,241 episodes, 57,256 ticks). | scripts/v5/playvid5.py |
| panel_outcomes.json | §3 captions | Per-arm counts of the video panel and the match with the original goal-aware panel. | scripts/v5/vidspec5.py |
| table_preregistered.md, table_goal_aware.md, table_confirmation.md, table_selfconsistent.md | §6.1–6.4 | Closed-loop tables (success, loss, final error, regret per selector and contract). | results/phase_5/5.29/{B, B_goal, B_goal_conf, B_goal_sc}/table.md |
| seeds5_B_confirm.md, seeds5_H_confirm.md | §5 | Three-seed offline tables on the sealed sets. | results/phase_5/analysis/ |
| 5.00/ | §2 figure | Registered systems contact sheet (5.00). | docs/cross_effector_wm_5/figures |

On the page the four concatenations are split into two ≤ 14 MB parts each (stream copy) for the artifact's per-file limit; the files here are the unsplit originals at the native 890 × 480 render resolution (x264 CRF 23).
