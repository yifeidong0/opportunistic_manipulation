# Phase 3.6 — Plan and ledger

Updated: 2026-11-11 12:50 CET. Status: **execution started 2026-11-11 12:39 CET; hard deadline 2026-11-12 00:39 CET (12 h, not extended automatically)**. Branch `nov_5_contact_graph_2_13`, start commit 77f9434d. Instruction: CLAUDE_INSTRUCTIONS_36.md (preserved).

## 0. Machine and resources at start (12:40)
- 20 cores, 31 GB RAM (26 GB available), one 8 GB GPU (idle), **29 GB free disk of 938 GB (97 % full)** — disk is the first resource risk; videos and play data are written at native size, so free space is checked before every large launch and intermediate renders are deleted after stacking.
- Guard: `scripts/guard/launch.sh <name> <mem> [--wait] -- <cmd>` (systemd user unit in bdex.slice, MemoryMax, no swap) and `scripts/guard/queue.py <jobs.txt> --parallel N --min-free-gb 14`. Standing limits from Phase 3.5: ≤ 11 workers in total, `--min-free-gb 14`, no browser-opening actions while jobs run.
- No bdex units active at start; no other user jobs.

## 1. Throughput baseline (from Phase 3.5 records, same simulator and controller family)
- Evaluation: a2rk core run, 1,039 trials in 2.28 h on 11 workers (peak 126 trials / 10 min, median 59 / 10 min under contention; mean 409 control ticks per trial) → **≈ 350–750 trials per hour at 11 workers**, i.e. one 1,039-trial arm ≈ 1.5–3 h.
- Play: 27 charged ticks / s per worker (Phase 3.5 smoke) → 200k charged ticks ≈ 2.1 worker-hours per arm.
- World-model training (W35, GeomWM32 architecture): see RUN_LOG_35 — to be re-measured on the first W36 fit.

## 2. Workload plan (planning targets; frozen counts are set in §5 after the first-hour measurement)
(filled in after the code survey, 13:30 at the latest)

## 3. Hypotheses, primary metrics, decision thresholds
(filled in with §2)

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
(set after the first-hour measurement; until then nothing is frozen)
