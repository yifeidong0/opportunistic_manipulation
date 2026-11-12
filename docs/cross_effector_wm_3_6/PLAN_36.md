# Phase 3.6 — Plan and ledger

Updated: 2026-11-11 15:30 CET. Status: **execution started 2026-11-11 12:39 CET; hard deadline 2026-11-12 00:39 CET (12 h, not extended automatically)**. Branch `nov_5_contact_graph_2_13`, start commit 77f9434d. Instruction: CLAUDE_INSTRUCTIONS_36.md (preserved).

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
**Frozen 2026-11-11 16:36 CET** (SELECTIONS_FREEZE_36.json holds the exact controller JSON and checkpoint hashes). OURS = `ours36`: MPC36 strict pre-filter (geo pre-score 2.5K, ws_guard 3 cm, fix_sweep, kin) + scene-geometry edge risk (w_edge36 1.0, margin 0.08 m) + orientation-first staged goals (0.8/1.5) + rigid attachment v2 + dynamics model W36-G (sha 382eb340ccb6263c). Reference `a2rk_ref` (W32 a900ce6969fff758). Development evidence (SMOKE36 paired, completed subset at the freeze; no CORE36 outcome read): ours36_w32 127 vs a2rk_ref 121 of 288 (p 0.29); ours36 99 vs ours36_w32 97 of 212 (p 0.85); ours36 96 vs ours36_u 96 of 208; ours36 99 vs a2rk_ref 92 of 214 (p 0.23); ablations on 105–111 pairs: nostage 52 vs 57, legacyfilter 52 vs 57, edge-0 51 vs 54 (all n.s.). W36-G is kept as pre-registered (the graph-guided play data enters the deployed model); G vs U is a tie on dev.
Frozen counts (budget decisions 17:30 and **18:30**; measured eval36 throughput is only ≈ 0.55 trials/min/worker, i.e. ≈ 1.8 min per 600-tick trial, so 11 workers deliver ≈ 1,600 trials before the 23:00 stop): **CORE36** ours36 and a2rk_ref run in the same predeclared hash order with 3 workers each until the stop; the primary comparison is paired on the common completed prefix and reported with the pending count (full 1,029 not reachable); ours36_w32 subset, pddm36 (first 20 of the prefix) and kpam36 (180-trial prefix) only if the chain reaches them. **CROSS_DEV36**: first 64 groups (498 trials), labels at 3 workers until ≈ 20:15, selectors fitted then on the labels present (reported with the pending count), frozen in SELECTIONS_FREEZE_36.json. **CROSS_TEST36**: first 32 groups (250 trials) executed once under ours36 for the offline lookup test. **DEPLOY36 execution dropped** (512 trials ≈ 15 worker-hours): the selection comparison rests on the CROSS_TEST36 lookup; the deploy plan (plan.json) is still produced offline. **FACTORIAL36**: first 72 base ids (216 derived trials). CATALOG36, kpam36-on-SMOKE36 and the SMOKE36 ablation remainders (nostage 148, legacyfilter 114, e0 108, ours36_u 214 of 288) stay partial unless workers free up..
## 6. User-authorized extension (instruction §13): W36-GR global graph-indexed diverse reset
**Status (2026-11-12 01:19 CET): DONE. GR collected (32/32, 98.5 % valid restores), W36-GR trained (sha 10038842deaefef8), wmeval and 540 paired trials complete; answers in REPORT §9: (a) GR > U but < G on coverage, (b) no prediction difference, (c) no control difference. Phase 3.6 closed.**
**Extension start 2026-11-11 22:05 CET; hard deadline 2026-11-12 10:05 CET (12 h).** The original preregistration (§1–§5) is untouched: CORE36 / CROSS_TEST36 / factorial / baseline / rendering queues keep priority and stop at 23:00 as planned; GR work uses free capacity only. New names: results/phase_3_6/play/GR, models/w36_GR, analysis/gr36_*, controller `ours36_gr` (= frozen ours36 with the W36-GR checkpoint only). Frozen before any outcome is read (written here at the §13.1 gate): GR contexts = the 32 PLAY_CONTEXTS_36 contexts and seeds of U/G; charged budget target 430k ticks (U 426,807 / G 437,632); K = 8 branches, same horizon; evaluation = wmeval36 held-out windows + SMOKE36 paired vs ours36 + the CORE36 common completed prefix (predeclared hash order) paired vs ours36.
Collector frozen 22:35 (play36gr.py sha256-16 8915fa0e94517e8a, commit after the smoke gate): primary GR arm resets to validated settled/root snapshots only (cov 0.75 / rand 0.20 / root 0.05; HOLD bucket off because 3 of 12 contact-holding restores lost the contact report in the smoke, valid rate 91.7 % < 95 %); settled/root restores 24/24 valid in the smoke. Budget: 32 contexts × 12,000 charged ticks (same job lines as arm G with the GR entry point). Evaluation (frozen before any GR outcome is read): wmeval36 held-out windows (W36gr added), SMOKE36 paired ours36_gr vs ours36 (288), CORE36 common completed prefix paired ours36_gr vs ours36 (the predeclared hash order; ours36 prefix = whatever is complete at 23:00), acquisition diagnostics gr36.py.
Paired control subset for ours36_gr (predeclared 23:05, before any GR outcome): SMOKE36 (288) and the predeclared 360-trial CORE36 subset (jobs/p36_core_subset_ids.txt, 10 per cell) intersected with the completed ours36 prefix (777); both paired against frozen ours36 (W36-G) and, where records exist, ours36_u (SMOKE36 only). Training: train36.sh 3000 GR (identical to U/G; launched automatically when all 32 GR sessions are COMPLETE and test_gr36 passes).
