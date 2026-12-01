# Phase 6.1 handoff (read first when resuming, e.g. from another account)

Updated: 2026-12-01 00:10 CET. Plan: EXECUTION_61.md. Decisions: DECISIONS_61.md (D1-D32, DW1-DW9). Chronology: RUN_LOG_61.md. Nothing is committed (user rule).
User standing rules: no idle time (fix and relaunch immediately), no questions, all jobs via scripts/guard, avoid OOM, update this file often,
videos at about 10 h of collection (about 12:30 on 11-28; EXECUTION_61 §9).


## CURRENT STATE (2026-11-30 10:29) -- read this block first; the sections below are the earlier history

- **12-01 00:00 (user): the laptop STOPS the Phase 6.1 collection** (timer bdex-p62_switch -> scripts/v62/switch62.sh stops bdex-p61_orch and
  bdex-p61_stats; running jobs finish their root) **and runs the Phase 6.2 coverage-driven play baseline instead** (docs/cross_effector_wm_6_2/
  HANDOFF_62.md, experiment E3.1). Do NOT relaunch bdex-p61_orch on the laptop. Laptop Phase 6.1 data end at 331 239 new-object
  transitions (min 471, median 535 per new combination; switch verified 00:00:11); the workstation continues and trains the final models.

- **Latest watchdog (23:26)**: healthy. New objects 316 499 transitions, layer 500 at 328 / 603 cells (min 452, median 508; layer 400
  complete since about 22:20), 18 workers, about 24 k transitions per hour (steady), no failures, no deactivations, no oomd kills; disk
  80 GB free; 23:00 sync pushed 2 commits. Nothing else is pending on the laptop: collection continues to the 2 000-per-cell cap with the
  resume command below. Merging with the workstation later: see the caveats in the merge note of WORKSTATION_61.md (shared per-cell
  manifest.json / variants.jsonl, job-directory check via the two ledgers, version filter, disk space).
- **Phase 6.2 (evaluation of H1-H3, paper Tables I-IV) is being prepared**: plan, code and smoke tests only, no large runs until the user
  says so; read docs/cross_effector_wm_6_2/HANDOFF_62.md. Its smoke units (bdex-p62_*) are finished and must not be relaunched by the 6.1 watchdog.

- **Laptop collects ONLY the nine new objects N01-N09** (603 cells; D32 / DW8, docs/cross_effector_wm_6_1/NEW9_61.md) since 10:24 on 11-30:
  `P61_ROOT_BASE=10000 P61_MAX_LAYER=2000 P61_SYSTEMS=N bash scripts/v61/orch61.sh start` (this is the resume command); control.json
  roots_per_job = 1 (tighter layer balance), 18 workers, v3 policy. The old 603 cells stopped at about 1 300 transitions each (856 k transitions).
  Watchdog note: state.json counts / total also include old cells whose last jobs finished after the switch; for the new objects use only
  cells whose name contains _N0 (e.g. python3 -c "...{k:v for k,v in counts.items() if '_N0' in k}...").
  New-object snapshots: the L<m>.json files of the old cells already exist, so no new L-snapshots are written for the new cells (counts are in state.json).
- **Hourly git sync with origin at every full hour** (user): systemd timer bdex-p61_gitsync (transient; re-create after a reboot):
  `systemd-run --user --unit=bdex-p61_gitsync --on-calendar='*-*-* *:00:00' --working-directory="$PWD" -E GITSYNC_EXCLUDE="paper/ jobs/p38_play_full.txt" -E GITSYNC_THEIRS=1 bash scripts/v61/gitsync61.sh`
  (scripts/v61/gitsync61.sh from the workstation: commits modified tracked files except the excluded ones, fetches, merges with origin preferred,
  pushes; incoming changes to collection / running code are NOT merged automatically -- log results/logs/p61_gitsync.log says REVIEW: then merge
  by hand and restart the orchestrator with the resume command above). roots_per_job = 1 is now also the code default (workstation DW9).
- Disk 87 GB free (11-30 10:30); data 22 GB for 856 k transitions (about 26 KB each); new objects add about 31 GB at 2 000 per cell.

- **Laptop (yif-GS66) collects v3** since 11:39 on 11-29 (D30; code = origin/phase6_1_collect 5535d1d1 incl. the workstation's v2 / v3
  policy DW1-DW4). Orchestrator bdex-p61_orch (collect61.py, Restart=always, ManagedOOMPreference=avoid), 18 workers, root base 10000,
  cap 2000 per cell (user), layers every 100 (snapshots L100 ... L2000). Data before 11:39 are D26 / v1 (no collection_version field).
  D31 (11:57): the 34 cells switched off under D26 are re-enabled for v3 (backup results/phase_6_1/inactive_d26.json); they are served first
  until they reach the other cells' layer (about 800), so new snapshots (L800+) appear only after that; the DW5 rule re-judges them on v3 roots.
- **No model checks on the laptop** (user, 11-29): bdex-p61_check is stopped on purpose (GPU training throttled laptop collection by about
  half). Checks and the four-model comparison run on the workstation (wscheck61.py, run4_61.sh, run4v3_61.sh; WORKSTATION_61.md).
- Results so far (laptop, D26 data, 94-trial route): L100 31/85, L200 36/85, L300 37/85, L500 33/85, all data (c2) 30/85; privileged
  simulator 56/85; offline accuracy rises with data (REPORT_61, results/phase_6_1/evalwm/summary.md).
- v3 controller result on the workstation (17:33): ceiling 57 -> 82 / 98, outcome DiT 41 -> 58 / 98 (REPORT_61). Pending for the user: MPC comparison of the laptop models with the v3 controller vs the privileged v3 controller (wscheck61 --contact3;
  deferred because the user asked for full collection effort -- run on the workstation or when collection may slow); the 100-transition video of v3 collection is DONE 13:2x (results/phase_6_1/videos/play_data_100_v3.mp4, copy in interesting_results/61; made by unit p61_qv3run = `QV3_MIN_CELLS=60 ... quickvid61v3.py run`, started 12:56 because only 71 cells had v3 data while the
  lagging re-enabled cells are served first: 100 transitions from 71 cells (29 second transitions from other roots), fixes
  the selection in results/phase_6_1/videos/quick100_v3/selection.json, renders 4 parts 2 at a time -> results/phase_6_1/videos/play_data_100_v3.mp4
  and interesting_results/61; rerun the same command to resume); geometry tables results/phase_6_1/geom61.npz
  must be rebuilt (scripts/v61/geom61.py, new fixture kinds rail20 / wall40 / ledge15) before any laptop training or evaluation.
- Resume (laptop): `P61_ROOT_BASE=10000 P61_MAX_LAYER=2000 bash scripts/v61/orch61.sh start` (state rebuilt from disk) and
  `bash scripts/guard/launch.sh p61_stats 2G --env opman -- bash scripts/v61/stats61_loop.sh` if the data card loop is not active.
- Watchdog checks: bdex-p61_orch active; state.json running close to 18; failed_last20 near 0; no systemd-oomd kills
  (`journalctl --since -35min | grep systemd-oomd`); bdex-p61_check inactive is expected.

## State: COLLECTING (since 02:29 on 11-28)

- Orchestrator unit bdex-p61_orch (scripts/v61/collect61.py, systemd Restart=always): layered quotas over 603 training cells
  (CELLS_61.json), 18 workers (results/phase_6_1/control.json), memory gate 12.5 GB, low-yield rule (inactive.json). Live state:
  results/phase_6_1/state.json; log results/logs/p61_orch.log; ledger results/phase_6_1/ledger.jsonl.
- Data: records results/phase_6_1/data/rec/<cell>/<task>/T61 (root json with phase61 variant + decision npz), per-tick branch stores
  results/phase_6_1/data/br/<cell>/<task>/j<id>. Milestone snapshots results/phase_6_1/snapshots/L<m>.json.
- Grasps GRASPS_61.json (103; D10), assets ASSETS_61.json (training objects; full 18-object build still running in unit p61_assets and
  overwrites the file when done), geometry tables results/phase_6_1/geom61.npz (unit p61_geom).

Running loops: bdex-p61_orch (collection), bdex-p61_check (train + MPC test route at each milestone and every 3.5 h; first due about
06:00 or at layer 100; table results/phase_6_1/checks/checks.md; training in env opman_gpu), p61_stats (data card results/phase_6_1/datacard.json +
source steering every 30 min). Throughput about 10 k transitions / h (CPU-bound, 18 workers).

## Next

1. Done 03:00-03:08: test objects merged (ASSETS_61 has T01-T10, X01-X08), geometry tables rebuilt, replay statistics (D18).
2. First model check: automatic (bdex-p61_check) at 06:12 (3.5 h after start; tag D61_c0) and at layer 100 (about 09:00, tag D61_L100, exactly 100 transitions per cell); verify (results/phase_6_1/checks/, results/logs/p61_check.log).
3. Videos at the LAYER-300 milestone (user): RENDERING since 19:33 (layer 300 complete 19:32; restarted 19:58 after 3 panels were killed by the 4 GB cap -> 6 GB per panel, at most 6 panels at a time, and panels that end without PANEL_DONE are relaunched automatically (they resume from finished segments); and the data-video order extended to 3 roots per cell = 1 772 roots so the panels fill 30 min; if p61_vids dies, FIRST set control.json workers back to 18, then relaunch). AUTOMATED by unit p61_vids (scripts/v61/vids61.py, started 18:3x) -- waits for snapshots/L300.json (expected about 18:45), sets workers 9, renders datavid (9 panels) -> mpcvid (9 panels, checks D61_L200,D61_L100) -> wmvid (4 panels, model D61_L200), stacks, copies to interesting_results/61, restores workers. If it died: rerun `bash scripts/guard/launch.sh p61_vids 3G --env opman -- python scripts/v61/vids61.py` (resumable; finished stacks skipped) and check control.json workers is 18 again. Selections are fixed once before rendering (datavid: videos/data/order.json; wmvid: frozen shard copy videos/wm/shards_frozen + videos/wm/selection.json), so resumed panels render the same items; delete these only to re-select. wmvid61 validation rows fixed 18:3x to the sha256 split of train61 (was root % 32, which included training rows). Manual commands:
   `bash scripts/guard/launch.sh p61_dv<p> 3G --env opman -- env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 python scripts/v61/datavid61.py panel --p <p> --minutes 30`
   for p = 0..8, then `python scripts/v61/datavid61.py stack` (data overview, 3x); `mpcvid61.py panel --p 0..8 --checks <check tags>` + stack (MPC
   routes, 6x); `wmvid61.py panel --p 0..3 --model results/phase_6_1/models/<latest> --minutes 10` + stack (world-model error, 2x).
   Reduce collection workers to about 9 while rendering (control.json).
4. Bare gripper (D9); REPORT_61.md (data card, checks, composition, throughput).

Git branch: phase6_1_collect (pushed; latest = D27 contact-hook speed-up; the laptop working tree is on it). Second machine (workstation yif-aloe): WORKSTATION_61.md (one command
`bash scripts/v61/setup_workstation61.sh`; 25 workers, root base 50000, cap 1 500). When it runs, cap the laptop at 500:
`bash scripts/v61/orch61.sh stop; P61_MAX_LAYER=500 bash scripts/v61/orch61.sh start`.

Ceiling run SIM_D26 done (15:5x): privileged simulator planner 56/85 vs learned D61_L100 31/85 on the same trials (REPORT_61 §4).

Note: state.json min_cell counted the 34 deactivated cells (showing 0) until the orchestrator is next restarted (fixed in collect61.py 16:5x); transitions_last_hour only covers the time since the last orchestrator start.

Videos status (23:32): data_overview.mp4 DONE (22:05) and mpc_routes.mp4 DONE (23:19), both frame-checked. WM-error video PAUSED at the user's request (night 11-28: collection efficiency first, no kills): 16 finished segments kept in results/phase_6_1/videos/wm (resumable). Resume it only when collection can spare CPU / memory (e.g. in the morning): `bash scripts/guard/launch.sh p61_vids3 3G --env opman -- python scripts/v61/vids61.py --max-units 3 --workers-render 14` (renders only the missing video, then copies all three to interesting_results/61 and restores the workers). Workers are 18. The 22:47-22:49 orchestrator kills were systemd-oomd (memory pressure of user@1000.service > 50 %, caused by leaking render units); orchestrator now has ManagedOOMPreference=avoid (also in orch61.sh; may be ignored for user units), so avoid running render units next to 18 workers.

Note: shard61 logs 'FAILED <cell> ValueError(need at least one array to stack)' for 22 cells at every check -- all are deactivated low-yield cells (inactive.json) without usable decision records; expected and harmless (same list at L300 and L500).

Thermal finding (11-29 04:55): while a check trains on the GPU, the shared laptop cooling throttles both processors (CPU mean 1.24 GHz at 94 C package, GPU 510 MHz with the thermal-slowdown flag); collection jobs take about 2x longer (4-6 -> 8-11 min, all sources), i.e. about 9-11 k instead of 18-19 k transitions / h for the 1-2 h of training per check. With checks every 3.5 h this costs roughly 20-25 % of the collection. Option for the user (not applied): train checks less often or on the workstation, or with fewer steps; the milestone checks are the ones the data-size ablation needs.

Data-size curve (11-29 05:5x): D61_L100 31/85, L200 36/85, L300 37/85, L500 33/85 (ceiling SIM_D26 56/85) -- plateau. Offline metrics DONE 07:31 (scripts/v61/evalwm61.py, results/phase_6_1/evalwm/summary.md, REPORT_61): accuracy improves with data (face AUROC 0.805 -> 0.873, rotation error on face changes 61.7 -> 47.8 deg) while closed loop is flat -> the limit is decision making, not model accuracy. Re-run for new models: `bash scripts/guard/launch.sh p61_evalwm 10G --env opman_gpu -- env OPLAY_DEVICE=cuda P39_CTX=p55 PYTHONPATH=src OMP_NUM_THREADS=2 python scripts/v61/evalwm61.py --models <tags>` (rows frozen in evalwm/rows.json; finished models skipped). Proposed next: decision regret on frozen candidate sets.

## Watchdog checklist (every 30 min)

state.json: `running` near workers_target, `failed_last20` near 0, `anon_gb` < 12.5, `total` increasing; units bdex-p61_orch / p61_check /
p61_stats active; `grep -l FAILED results/logs/p61_w_*.log` for new failures (an argparse bug wasted 02:58-03:08, see RUN_LOG).

## Resume commands

```
bash scripts/v61/orch61.sh start          # collection orchestrator (counts rebuilt from disk; restart-safe)
bash scripts/v61/check61.sh start         # periodic train + MPC test loop (after step 1 above)
bash scripts/v61/orch61.sh status
touch results/phase_6_1/.pause            # pause new jobs; rm to resume
echo '{"workers": 12}' > results/phase_6_1/control.json   # worker target, read live
```
