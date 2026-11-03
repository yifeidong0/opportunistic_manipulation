# Phase 2.10 run log

Start: **2026-11-03 16:54 CET**. Deadline (18 h): **2026-11-04 10:54 CET**. Final 90 min (09:24-10:54) reserved for evaluation provenance, artifacts and writing.
Branch `nov_3_cross_fixture_2_10` from parent commit `cc9e064` (branch `nov_3_fixture_play_2_9`).
Machine at start: 20 CPU threads, 31 GB RAM (23 GB available), RTX 3080 Laptop 8 GB (idle), disk 79 GB free (92 % used), no bdex-* jobs running.

## Entries (newest last)

- 16:54 Start. Read PHASE_2_10_CLAUDE.md, Phase 2.9 RESULTS/FAILURES/DECISIONS/HANDOFF/FROZEN_29/CONFIG. Created branch and `results/oplay210/`.
- 17:05 Splits frozen (`SPLITS_210.json`; its "frozen" field says 18:10 by a typing error, the file was written at 17:06), manifests dev (360) and official (1,440) written.
- 17:15 Commit 7dd9af6: benchmark, eval210, MPC210, tests (6 pass, incl. exact equality of the masked planner with the 2.9 planner on rotation goals). Smoke: base29 and twmf ran 4 dev trials each without error.
- 17:16 Queue `q210_dev1`: dev panel × {base29, tw, twm, fs, twmf} = 1,800 trials, 14 parallel, snapshot s1. Throughput about 40 trials per minute.
- 17:25 Transfer archive built: 61,481 contact events of the 8 benchmark tools on the 21 training objects (Phase 2.9 rounds f1, f2, u1, c1).
- 17:30 Queue `q210_play1`: RQ2 play arms A-D seed 1 (40 jobs, 15k simulated ticks each) + uniform validation (11 jobs, 3k ticks), snapshot s2, sharing the 16-slot budget with the dev queue (global prefix p210).

## Job ledger

| Job list | What | Snapshot | Started | Status |
|---|---|---|---|---|
| `jobs/p210_dev1.txt` | dev panel, 5 controllers, 450 jobs of 4 trials | s1 (7dd9af6) | 17:16 | running |
| `jobs/p210_play_s1.txt` | RQ2 play A-D seed 1 + validation | s2 (7dd9af6 + play210, train28 edits) | 17:30 | running |
- 17:28 The user is working in Chrome and asked to mind memory: queues restarted with at most 12-15 simulation jobs and a 9 GB free-memory floor; per-queue caps (play ≤ 6, shadow ≤ 3).
- 17:30 Shadow decision suite queued (`jobs/p210_shadow_s1.txt`, 119 development trials, 3 decisions each, snapshot s3). GPU: `g210_r0` (RQ2 zero-budget control) finished 17:39; chain `jobs/p210_gpu.txt` (c3, e3, then 12 RQ2 fine-tunes that wait for the play budgets on disk).
- 17:35 Live page published: https://claude.ai/artifact/6wGyfn5DYTpQwfpTbB7GXx.
- 17:37 Paired no-fixture dev manifest (240 trials) queued for base29 and twmf (`jobs/p210_nf1.txt`).
- 17:42 eval210 now logs joint positions per tick (snapshot s6 onward): videos are exact kinematic replays of counted trials (`scripts/v210/render210.py`), tested on a development trial.
- 17:45 CEM variants cemx, cemb queued on the dev panel (`jobs/p210_dev2.txt`, snapshot s6).
