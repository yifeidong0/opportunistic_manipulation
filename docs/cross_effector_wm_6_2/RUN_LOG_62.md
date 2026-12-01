# Phase 6.2 run log (smoke tests only so far; no large run has been started)

All times CET, laptop. Smoke outputs were under results/phase_6_2/cov_smoke*, smoke_orch and subsets/*_smoke.json (not used for any result; deleted 12-01 09:18 at the user's request).

| Time (11-30) | Unit | What | Outcome |
|---|---|---|---|
| ~20:45 | p62_smoke1 | cov62, 026g0_N02 (sponge x thin box N02), repose, `--stop-rot 0` | crash: ZeroDivisionError in mpc57sd (stop thresholds divide); fixed with `--stop-rot 0.01 --stop-pos 0.01` |
| ~20:50 | p62_smoke2 | same | works: 11 transitions, 11 simulations reused (no double simulation), 31 steps per transition; both episodes lost the object (push off the table) -> geometric guard (E3) |
| 20:58 | p62_smoke3 | same, with guard | crash at the end: KeyError 'guarded' (counter not initialized); fixed |
| 21:00 | p62_smoke4 | same, 4 roots | 18 transitions in 94 s (single job, incl. start-up); 2 of 4 roots unusable (NO_ROOT, NO_GOAL_RULE: unstable thin-box starts) -> start-failure penalty and random tie-break (E8); one root spent 2 of 10 decisions on infeasible skills -> whole-pool feasibility check (E7) |
| 21:05-21:08 | p62c_orch_smoke3 | collect62 orchestrator, 2 cells (043g0_T01, 026g0_N02), 2 workers, layer 20 | 46 transitions in 160 s with 2 workers; layered quotas, ledger and per-root count files work; jobs on N02 often end with no completed root (thin box). Earlier orchestrator smokes: empty milestone list for a cap below 100 and missing constants (fixed). Data deleted afterwards; state and ledger kept in results/phase_6_2/smoke_orch |
| 21:08 | p62_shardtest3 | shard62 on the smoke data | 18 samples; needed `--min-ok 1` (rank55 drops decisions with < 3 successful candidates; E6) |
| 21:09 | p62_cov2dtest2 | cov2d62, our data (2 cells) vs the smoke data | all five outputs written (xy maps, face x yaw, outcome classes, PCA, stats) |
| 21:13 | (python) | budget62 match on the smoke cell | coverage 18 transitions / 725 steps vs ours 15 / 714 steps |
| 21:15 | p62_smoke5 | 043g0_T01 (screwdriver x wood block), reposition, 4 roots, whole-pool check | 31 transitions in 139 s, no object lost (guard: 208 candidates down-weighted); one root next to a fixture had no feasible skill for 9 decisions (252 rejected checks) -> stuck rule (E12) |
| 21:18 | p62_smoke6 | same roots, stuck rule, visits counted on execution only | 29 transitions in 129 s (4.4 s per transition, single job while the 18 Phase 6.1 workers ran); no object lost; rejected checks 300 -> 136; the stuck root skipped 7 decisions; 40.3 simulated steps per transition. Families executed: slide, yaw arc, pivot, poke, fixture seat |
| 12-01 00:00:06 | bdex-p62_switch | switch62.sh: Phase 6.1 laptop orchestrator and data-card loop stopped (last count 331 239 new-object transitions, min 471, median 535 per combination; running Phase 6.1 jobs finished their root), bdex-p62c_orch started (E3.1: 1 206 combinations, layers up to 500, 18 workers, 4 roots per job) | active at 00:00:11 |
| 00:01 | bdex-p62c_orch | memory gate stopped one coverage job (14.9 GB while Phase 6.1 jobs were still finishing; transient) | 1 job lost |
| 00:05-00:07 | p62_smoke7 | goal fallback (E15) on the four dropped face-goal roots of 005g3_N01 | 4 / 4 roots, 40 transitions, 4 fallbacks |
| 00:08 | E3.1 | first 8 min: 481 transitions; roots DONE 79, NO_GOAL 9, NO_GOAL_RULE 14, NO_ROOT 4 (before the fallback took effect) | running |
| 00:11 | watchdog | E3.1 healthy: 641 transitions, 18 workers, roots DONE 97 / NO_GOAL 9 / NO_GOAL_RULE 14 / NO_ROOT 4 (rejections all before the 00:07 fallback; 6 fallbacks since), no failures, no oomd kills; 6 Phase 6.1 jobs still finishing | running |
| 00:24 | watchdog | E3.1 healthy: 2 423 transitions, 18 workers, no failures / kills; Phase 6.1 jobs all finished 00:16; rate about 10 k per hour (00:15-00:20), below the 13-15 k estimate -> projected L500 at about T0 + 60 h | running |
| 00:53 | watchdog | E3.1 healthy: 7 262 transitions, 18 workers, no failures / kills; steady rate 9.6 k per hour (00:20-00:50) -> projected L400 at T0 + 50 h, L500 at T0 + 63 h | running |
| 01:23 | watchdog | E3.1 healthy: 12 007 transitions (9 584 in the last hour), 17-18 workers, no failures / kills; projection unchanged | running |
| 01:53 | watchdog | E3.1 healthy: 16 782 transitions (9 520 in the last hour), 17-18 workers, no failures / kills; projection unchanged | running |
| 02:24 | watchdog | E3.1 healthy: 21 749 transitions (9 742 in the last hour), no failures / kills; 4 held workstation commits (collect61 DW12, gitsync61 retry, docs) reviewed and merged by hand, pushed | running |
| 02:53 | watchdog | E3.1 healthy: 26 459 transitions (9 707 in the last hour), 15-18 workers, no failures / kills; projection unchanged | running |
| 03:22 | watchdog | E3.1 healthy: 31 430 transitions (9 881 in the last hour), 17-18 workers, no failures / kills; projection unchanged | running |
| 03:52 | watchdog | E3.1 healthy: 36 482 transitions (10 023 in the last hour), 15-18 workers, no failures / kills; projection unchanged | running |
| 04:22 | watchdog | E3.1 healthy: 41 276 transitions (9 846 in the last hour), 1 194 / 1 206 combinations started, 18 workers, no failures / kills; projection unchanged | running |
| 04:52 | watchdog | E3.1 healthy: 46 381 transitions (9 899 in the last hour), all 1 206 combinations have data (min 28, median 39), 18 workers, no failures / kills; projection unchanged | running |
| 05:22 | watchdog | E3.1 healthy: 51 294 transitions (10 018 in the last hour), min 31 / median 40 per combination, 17-18 workers, no failures / kills / deactivations; projection unchanged | running |
| 05:52 | watchdog | E3.1 healthy: 56 279 transitions (9 898 in the last hour), min 33 / median 40 per combination, 16-18 workers, no failures / kills / deactivations; projection unchanged | running |
| 06:22 | watchdog | E3.1 healthy: 61 067 transitions (9 773 in the last hour), min 35 / median 40 per combination, 16-18 workers, no failures / kills / deactivations; projection unchanged | running |
| 06:53 | watchdog | E3.1 healthy: 65 825 transitions (9 546 in the last hour), min 38 / median 56 per combination, 17-18 workers, no failures / kills / deactivations; projection unchanged | running |
| 07:23 | watchdog | E3.1 healthy: 70 382 transitions (9 388 in the last hour, slow downward drift), min 40 / median 63 per combination, 16-18 workers, no failures / kills / deactivations | running |
| 07:52 | watchdog | E3.1 healthy: 75 226 transitions (9 520 in the last hour), min 40 / median 67 per combination, 14-18 workers, no failures / kills / deactivations | running |
| 08:22 | watchdog | E3.1 healthy: 80 155 transitions (9 773 in the last hour), min 40 / median 70 per combination, 16-18 workers, no failures / kills / deactivations | running |
| 08:52 | watchdog | E3.1 healthy: 85 185 transitions (9 820 in the last hour), min 50 / median 72 per combination, 17-18 workers, no failures / kills / deactivations | running |
| 09:18 | cleanup (user) | removed: conda package cache (`conda clean --all`, 11.9 GB), trash (except about 100 KB owned by root), ~/.cache/vscode-cpptools, ~/.cache/genesis, ~/.cache/huggingface, Phase 6.1 data-video segment files (panels and data_overview.mp4 kept; datavid61 re-renders missing segments), datacard_cache.json, __pycache__, the 6.2 smoke outputs. Free disk 76 -> 194 GB. E3.1 unaffected (orchestrator active, 17-18 workers) | done |
| 09:22 | watchdog | E3.1 healthy: 89 927 transitions (9 831 in the last hour), min 61 / median 74 per combination, first 16 combinations at layer 100, 17-18 workers, no failures / kills / deactivations; disk 194 GB free | running |
| 09:52 | watchdog | E3.1 healthy: 94 593 transitions (9 428 in the last hour), min 65 / median 76 per combination, 79 at layer 100, 16-18 workers, no failures / kills / deactivations | running |
| 10:18 | p61_pull_ws | workstation Phase 6.1 data (92 GB) -> laptop over Tailscale (5.2 MB/s raw test); pre-checks: 0 job-dir collisions, disjoint roots, identical manifests | running |
| 10:23 | watchdog | E3.1 healthy: 99 255 transitions (9 328 in the last hour), min 68 / median 79 per combination, 169 at layer 100, 17-18 workers, no failures / kills / deactivations; data pull stage 1 running | running |
| 10:50 | watchdog | E3.1 healthy: 103 461 transitions, min 70 / median 80, 267 combinations at layer 100, 17-18 workers, no failures / kills; pull stage 1 (rec) about two thirds done | running |
| 10:55 | review + watchdog | git in sync (nothing new from the workstation yet); E3.1 healthy, 103 952 transitions; pull stage 1 nearly done; corrected four timestamps written ahead of the clock in EXECUTION / STATUS / PAPER_CHANGES | running |
| 11:07-11:15 | transfers / W2 | laptop v3 rec upload to the workstation started 11:07 (1.8 GB, 37 624 files); W2 (OOD set completion) launched on the workstation over ssh 11:11 (107 / 208 roots at start); pull stage 1 (rec) complete 11:05; E3.1 healthy 107 190 transitions | running |
| 11:17-11:19 | user / W1 | laptop -> workstation upload paused by the user (1 771 of 8 650 laptop v3 roots on W; one root partly copied, not completed because the user paused the upload); W1 shards (18 units) and W1b geometry launched on the workstation over ssh with the data present | running |
