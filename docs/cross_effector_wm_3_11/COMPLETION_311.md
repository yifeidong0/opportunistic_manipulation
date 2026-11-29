# Phase 3.11 — completion matrix

Updated 2026-11-18 18:17 CET. Status words: **done** (measured, records on disk), **partial** (some records; denominators stated), **running**, **pending** (not started), **not planned in this run** (with reason). Section numbers refer to CLAUDE_INSTRUCTIONS_311.md.

| § | Requirement | Status | Evidence / note |
|---|---|---|---|
| 2 | Startup log (branch, dirty files, jobs, RAM/VRAM/disk, versions) | done | results/phase_3_11/audit/startup_*.json |
| 5.1 | Canonical inventory of the 47 tool identities, targets, fixtures, meshes, exclusions | done | INVENTORY_311.json (47 loadable of 54 catalogued; 7 excluded with reasons) |
| 5.1 | Decomposed collision for objects and tools; hashes | done | object decomposition (Phase 3.10 cache) + tool CoACD for all 47 (audit/tooldecomp311.json) |
| 5.1 | Same finite-table scene for every arm; edge-proximal and interior starts | done (scene) / partial (starts) | scene311; FINAL311 has 69 / 480 edge-proximal starts (A4) |
| 5.2 | SO(3) grasp synthesis, 8–16 diverse grasps per tool | not run (code written) | `grasps311.py` written, not run (compute); every run used the Phase 3.9 bank (328 grasps, 19 tools with ≥ 8) |
| 5.3 | Multiple contact patches | implemented, not used | phase311/patch311.py (not in any measured run) |
| 6 | Shared contact-closed repertoire incl. yaw, edge flip, second tip | done (v2) | exec311 / prims311b / edge311 / yaw311b; same executors in collection, oracles, models, control |
| 7 | 8-pair smoke grid, heat maps, proposed / rejected logs | done (stopped early by rule) | SMOKE311 (v1, 62 paired cells, A3); SMOKE311B (fresh sample, 120 / 152 paired cells, stopped 23:18 when the 80 % target was out of reach); heat maps (covfig311); RESULTS §2 |
| 7 | O2 / O3 oracles with fresh-scene verification | done | coverage311 / coverage311b; reproducible-by-construction search v3 (coverage311c, S1c: 0 / 44 multi-tip cells) |
| 7 | O1 same-pool learned vs measured | partial (development) | S3b / S3c: macro models and the planner's cost on S1's 282 executed candidates from real states (privileged replay); ITERATION_311 |
| 7 | Gate G1 | **not passed** (v1 and confirmation): single-tip 28 / 82 = 34 % (target ≥ 80 %), multi-tip 0 / 38, item 3 +8.5 pp (5 / 0, p = 0.062) | GATES A3; RESULTS §2 |
| 8.2 | Matched collectors U / P / G1 / G2, equal charged-tick budget | done (seed 0) | play311.py; 40 contexts × 7,500 ticks; analysis/play311_s0.json; RESULTS §4 |
| 8.2 | Matched-root microstudy | not run | compute |
| 8.2 | Three collection seeds | partial (seed 0 only) | seeds 1–2 not feasible in this window alongside FINAL311 |
| 9 | L1 / L2 training and offline gate G2 | done: no L2 passes; L1 only the uniform-play fine-tune passes (ranking) → all closed-loop arms diagnostic (A7) | analysis/l2eval_s0.json, gate2_s0.json, wmeval311_s0.json; RESULTS §5 |
| 10 | Hierarchical MPC with the v2 repertoire; adaptive common caps | done (implemented, run on DEV311 and FINAL311) | plan311 / eval311; caps in manifests |
| 11 | Frozen 480-scene final panel (ID / instance / category OOD) | done (five arms, seed 0; 14 evaluator crashes reported with two sensitivity treatments) | MANIFEST_311_final.json (A4); eval/final/<arm>; analysis/final311.json; RESULTS §7 |
| 11 | Selection panel (≥ 400 scenes per selector) | not planned in this run | compute: see HANDOFF forecast |
| 12 | Full-benchmark arms (anchor, H-U, H-P, H-G1, H-G2, Flat-G2, no-edge, Simulator-H) | done: anchor, H-G2 (ours311), Flat-G2, H-P, H-U (principal contrasts null, Holm p = 1.0; all 3.5–4.8 pp below the anchor); not run: H-G1, no-edge, Simulator-H (compute) | RESULTS §7; post-hoc deficit attribution + A1 / A1-F (RESULTS §7, ITERATION) |
| 13 | Edge-eligible panel ≥ 400 per method | not run (compute) | no edge-gain claim is made; FINAL311 has 4–11 edge-flip episodes per arm |
| 15 | Artifacts: coverage heat maps, graph-growth video, WM video, paired controller video, 2×3 overview | done except the graph-growth video | heat maps; WM video (wm_G2_n2); play grid; paired anchor-vs-ours video (cmp311); 2 × 3 overview (ov311); 3 × 3 mosaic (mos311, 108 episodes); page published 18:15 (private), copies in interesting_results/311 |
| 16 | Paper update (proposal, no experiment section) | done (method and discussion revised; 5 pages + references; verify_pdf PASS) | docs/cross_effector_wm_3_11/paper, PAPER_SKETCH_311.md |
| 17 | Final autonomous handoff and report | done | REPORT_311.md (Chinese report), HANDOFF_311.md; page https://claude.ai/artifact/2z5znFNjWY82UkNno7fXf8 (v3) |
| — | Development loop after the user's repair plan (11-17 23:16) | done | ITERATION_311.md: S1, S1e, S1c, S2a, S3b / S3c, S1-CL, S2-CL, 2 × 2, A1 (none adopted); A1-F post-hoc with a seed placebo |
