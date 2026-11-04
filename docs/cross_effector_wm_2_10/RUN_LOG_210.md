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
- 17:50-18:45 Development queue focused on base29 vs twmf (DECISIONS 9); c3 finished 18:09 (29 min), dev comparison c3 queued; hold variant queued 18:15; e3 finished 18:45, dev comparison queued. Validity-threshold bug fixed 18:12 (DECISIONS 12). Base29 dev panel complete 18:30.
- 18:50 User: world-model evaluation must weigh position and orientation together (DECISIONS 15); WM error job restarted with the combined metric.
- 19:00 User closed Chrome and asked for more efficient CPU/GPU use. Found the GPU idle since 18:45: `wait_play.py` parsed `--n 11` as a data folder and waited for 22 datasets (all play had finished: A1-D1 11 datasets each, 173-176k simulated ticks per arm; validation 10 datasets, 35k). Fixed; GPU chain restarted with two trainings at a time (30 % GPU memory cap each); WM error evaluation moved from CPU to GPU; job-slice CPU quota raised to 1800 % for this boot only (`--runtime`); slice memory cap unchanged at 18 GB.
- 19:02 Two RQ2 fine-tunes crashed at the start with CUDA out of memory under the 30 % cap (each needs about 2.5-3 GB); cap raised to 40 % with expandable segments; the GPU chain restarted cleanly at 19:03 (queue `.done` entries of crashed jobs removed by hand; a queue marks any stopped job as done, so jobs are stopped only together with their queue).
- 19:30 Separate per-variant queues starved each other (the newest queue took freed slots). Replaced by one interleaved list `jobs/p210_devall.txt` (c3, c3mean, mean, e3, twmf on the dev panel; 1,202 trials left, cell by cell across controllers so paired comparisons advance together; trials of running jobs excluded). Snapshot s8 for all (no behavioural code change for these controllers since s1). Figure generator `scripts/v210/figures210.py` written.
- 19:50 User reopened Chrome: queues back to at most 13 simulation jobs and a 9 GB free-memory floor (GPU queue 8 GB); the RQ2 closed-loop queue (wrench panel, base29, r0, A-D at full budget) starts with the same limits.
- 20:50 User closed Chrome: simulation queues back to 16 jobs and a 6 GB floor, GPU queue 4 GB.
- 23:00-01:54 Overnight development rounds (DECISIONS 23-31): rotation first falsified; c5/c5w/c6w world models (c5w best offline); combinations c3tw, c3twc, c5wtw, c5wtwc, c3tf; privileged simulator-ranking bound on 50 dev trials; legacy guard for every candidate.
- 01:54 **Frozen** (DECISIONS 32). Official queue `jobs/p210_official.txt` (720 jobs, 2,880 trials, ours and base29 interleaved) and legacy queue `jobs/p210_legacy_ours.txt` (288 jobs, 1,728 trials), both from snapshot `frozen`, 16 jobs, 6 GB floor. Resume: `python scripts/v210/jobs.py --ctrl ours base29 --manifest official --name official --snap frozen --interleave` and `python scripts/v210/jobs_legacy.py --ctrl ours --snap frozen`, then the two queue lines in `scripts/v210/freeze210.sh`.
- 03:30 Official run at 574 (ours) + 569 (base29) of 1,440 trials each and 223 of 288 legacy cells; about 26 trials per minute; expected end about 04:50. Partial official numbers are level for ours and base29 (about 64 % in both the in-domain and the out-of-domain cells). Post-official waiters ready: `x210_post2` (no-fixture pairs, second seed, all videos), `x210_mpcviz` (planner-at-work videos with reproduction check), `x210_posthoc` (400-tick sensitivity, 48 proposals; post hoc).
- 05:10 systemd-oomd killed the planner-video job twice and one mosaic panel render (memory pressure: jobs loading all 2,880 full official records at once; swap full). Fixed: light record loading for selection, renders at most 4 at a time with an 8 GB floor, post-hoc queue 3. Killed items re-queued (`jobs/p210_render2.txt`).
- 05:40 Page-cache thrashing (job slice at its 18 GB cap: six mosaic renders at about 1.8 GB each plus 16 simulations; 4 GB/s re-reads, memory stalls 45 %): no trial finished between 05:08 and 05:38. Load cut: renders 3 at a time (`jobs/p210_render3.txt`, priority mosaics of ours, 2x3, pairs, planner videos, then mosaics of base29), simulations 10, post-hoc runs paused.
- 06:30 Post-hoc round running (DECISIONS 33-34): improvement candidates on dev, official no-fixture pairs (240/960), second seed (275/360), 400-tick budget (195/360). Ablation reels and the fixture-pair reel queued.
- 05:02 Official evaluation complete. 05:05-07:50 post-official: no-fixture pairs (958 of 960), second seed (360), 400-tick budget (360), improvement round (DECISIONS 33-37), all videos (mosaics of ours and base29, 2x3, pairs, planner, WM, play, fixture pairs, ablation reels) and the final report. 05:08-05:38 lost to page-cache thrashing (fixed).
- 07:41-08:44 Iterative official re-run of ours_hold: 860/1,378 (62.4 %), +1.8 points over the frozen controller, no trial lost (DECISIONS 37). Final page published 08:45.
- 10:14 400-tick official sensitivity of ours_hold complete: 923/1,378 (67.0 %), +63 / -0 against 300 ticks (DECISIONS 41).
- 10:35 Video fixes (in-scene goal ring, orientation sidebar on same-trial reels) tested on single episodes; goal-fixture audit and benchmark v2 manifests (`official_v2`, `dev_v2`) generated, not evaluated; re-run awaits user approval (DECISIONS 42).
- 11:30 Videos re-rendered (in-scene goal ring, orientation sidebars; mosaic step OOM-killed under 1G, rerun with 4G) and page republished. v2 re-run (ours_hold + base29, official_v2, 500 ticks) queued 11:28.
- 11:48 Chrome open: v2 queue restarted at 12 parallel, min free 8 GB, job slice capped at 15 GB (runtime).
- 13:44 v2 re-run paused by the user to start Phase 2.11: ours_hold 1,127/1,440, base29 1,120/1,440 on disk; no partial files; job slice cap back to 18 GB.
