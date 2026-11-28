# Phase 6.1 handoff (read first when resuming, e.g. from another account)

Updated: 2026-11-28 15:55 CET. Plan: EXECUTION_61.md. Decisions: DECISIONS_61.md (D1-D27). Chronology: RUN_LOG_61.md. Nothing is committed (user rule).
User standing rules: no idle time (fix and relaunch immediately), no questions, all jobs via scripts/guard, avoid OOM, update this file often,
videos at about 10 h of collection (about 12:30 on 11-28; EXECUTION_61 §9).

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
3. Videos at the LAYER-300 milestone (user; results/phase_6_1/snapshots/L300.json appears; expected about 18:00 on 11-28), scripts ready and tested:
   `bash scripts/guard/launch.sh p61_dv<p> 3G --env opman -- env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 python scripts/v61/datavid61.py panel --p <p> --minutes 30`
   for p = 0..8, then `python scripts/v61/datavid61.py stack` (data overview, 3x); `mpcvid61.py panel --p 0..8 --checks <check tags>` + stack (MPC
   routes, 6x); `wmvid61.py panel --p 0..3 --model results/phase_6_1/models/<latest> --minutes 10` + stack (world-model error, 2x).
   Reduce collection workers to about 9 while rendering (control.json).
4. Bare gripper (D9); REPORT_61.md (data card, checks, composition, throughput).

Git branch: phase6_1_collect (pushed; latest = D27 contact-hook speed-up; the laptop working tree is on it). Second machine (workstation yif-aloe): WORKSTATION_61.md (one command
`bash scripts/v61/setup_workstation61.sh`; 25 workers, root base 50000, cap 1 500). When it runs, cap the laptop at 500:
`bash scripts/v61/orch61.sh stop; P61_MAX_LAYER=500 bash scripts/v61/orch61.sh start`.

Ceiling run SIM_D26 done (15:5x): privileged simulator planner 56/85 vs learned D61_L100 31/85 on the same trials (REPORT_61 §4).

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
