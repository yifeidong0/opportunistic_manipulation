# Phase 3.6 — Plan and ledger

Updated: 2026-11-11 13:05 CET. Status: **execution started 2026-11-11 12:39 CET; hard deadline 2026-11-12 00:39 CET (12 h, not extended automatically)**. Branch `nov_5_contact_graph_2_13`, start commit 77f9434d. Instruction: CLAUDE_INSTRUCTIONS_36.md (preserved).

## 0. Machine and resources at start (12:40)
- 20 cores, 31 GB RAM (26 GB available), one 8 GB GPU (idle), **29 GB free disk of 938 GB (97 % full)** — disk is the first resource risk; videos and play data are written at native size, so free space is checked before every large launch and intermediate renders are deleted after stacking.
- Guard: `scripts/guard/launch.sh <name> <mem> [--wait] -- <cmd>` (systemd user unit in bdex.slice, MemoryMax, no swap) and `scripts/guard/queue.py <jobs.txt> --parallel N --min-free-gb 14`. Standing limits from Phase 3.5: ≤ 11 workers in total, `--min-free-gb 14`, no browser-opening actions while jobs run.
- No bdex units active at start; no other user jobs.

## 1. Throughput baseline (from Phase 3.5 records, same simulator and controller family)
- Evaluation: a2rk core run, 1,039 trials in 2.28 h on 11 workers (peak 126 trials / 10 min, median 59 / 10 min under contention; mean 409 control ticks per trial) → **≈ 350–750 trials per hour at 11 workers**, i.e. one 1,039-trial arm ≈ 1.5–3 h.
- Play: 27 charged ticks / s per worker (Phase 3.5 smoke) → 200k charged ticks ≈ 2.1 worker-hours per arm.
- World-model training (W35, GeomWM32 architecture): see RUN_LOG_35 — to be re-measured on the first W36 fit.

## 2. Workload plan (planning targets; frozen counts in §5)
Fresh manifests (scripts/v36/manifest36.py, salt `:36`, 2.10b goal/clearance rules, fixtures lowered to {2, 5, 8, 10} mm after placement; thin-upright rule applied before any outcome):

| set | trials | purpose |
|---|---|---|
| CORE36 (`MANIFEST_36_core.json`) | 1,029 (36 cells x 30 fresh draws; 51 thin-upright removed) | main paired comparison OURS vs a2rk_ref; literature arms on a balanced prefix |
| SMOKE36 | 288 (6 dev tools x 4 grasps x 6 dev objects x {none, low}) on 12 fresh scenes | development of the inner controller; every variant is paired here |
| CROSS_DEV36 | 999 (128 task groups x up to 8 configurations, 21 training targets) | selector training labels under the frozen inner controller |
| CROSS_TEST36 | 500 (64 groups x up to 8, all 36 targets) | selector regret / ranking by lookup on the identical candidate pool |
| DEPLOY36 | 256 fresh tasks, configuration chosen by the selector arms | end-to-end selection comparison (common paired denominators) |
| CATALOG36 | 206 (27 extra tools x 8, cycling grasps; 10 thin-upright removed) | coverage of every usable tool instance |
| FACTORIAL36 | 288 CORE36 fixture trials (8 per target) x {tool+none, bare+fix, bare+none} = 864 derived trials | 2 x 2 effector x fixture interaction; tool+fix = the CORE36 record |

Play: 32 contexts (24 tools, 18 training targets, 5 fixture categories, grasps cycled) x 12k charged ticks per arm (U, G), heights uniform in [1.5, 10] mm per scene (PLAY_CONTEXTS_36.json). Teacher arm not collected (gate failed in 3.5: 46/777 complete sequences).

## 3. Hypotheses, primary metrics, decision thresholds (frozen before the untouched runs)
Primary family (Holm over the three):
1. **H1 (control):** OURS (explicit strict pre-filter + scene-geometry edge risk + orientation-first staging + graph-trained low-fixture model W36-G) beats the faithful a2rk_ref (W32, legacy filter fallbacks) on CORE36: paired success counts, exact McNemar, p < 0.05. Secondary: object losses, invalid starts, per-stratum and per-height counts.
2. **H2 (selection):** the general WM+outcome selector beats the fresh universal-fixed configuration on DEPLOY36 (paired, McNemar p < 0.05).
3. **H3 (category):** category-specialized selector vs universal-fixed on supported categories (p < 0.05); shared-general vs specialized also reported.
Mandatory ablations on SMOKE36 (paired against the matching parent): G36 -> U36 model; W36-G -> W32; no staging; legacy filter; edge 0; random feasible ranking; selector without WM features (offline, CROSS_TEST36). Development selection uses SMOKE36 only; CORE36 outcomes are not read until the controller is frozen (§5).
Expected failure modes: low fixtures may not arrest sliding (measured by fixture-contact ticks and the fixture-assisted/induced counts); the strict filter may reject every proposal (counted f_empty; the planner holds and replans); W36 trained on 24 tools may lose to W32 (17 tools, 5x more data) — reported, OURS keeps W36-G as requested.

## 4. Schedule (actual wall time)
| window | planned | actual |
|---|---|---|
| 12:39–13:25 | inspect repo / resources; ledger; audit low-fixture geometry, attachment, runtime flags; freeze category mapping, split rules, workload estimate | started |
| 13:25–14:55 | OURS plumbing (explicit filter config + counters, staging, edge cost from table geometry, bare adapter), B1/B2 adapters, smoke/probes, start U/G collection and fresh a2rk reference | |
| 14:55–16:10 | teacher/lever probes; W36-U / W36-G training; candidate ranking + dev comparisons; **no new mechanisms after 16:10** | |
| 16:10–16:40 | freeze inner controller, assets, checkpoints; start CORE36 queues and crossed selection labels | |
| 16:40–18:10 | model diagnostics; fit selectors (freeze ≤ 18:10); ablations | |
| 18:10–22:55 | large paired control / selection / factorial suites; low-priority rendering | |
| 22:55–23:55 | finish priority cells; reconcile; tables, failures, videos | |
| 23:55–00:39 | QA report/artifact; checkpoints and resume commands; stop queues; handoff | |

## 5. Frozen workloads
13:05: measured throughput so far: play36 50 charged ticks/s/worker (12k-tick session ≈ 4 min); eval36 a trial ≈ 5–150 s (mean ≈ 40 s at 600 ticks). Nothing frozen yet; the freeze is written here at the latest 16:40 with the exact controller JSON and checkpoint hashes.
