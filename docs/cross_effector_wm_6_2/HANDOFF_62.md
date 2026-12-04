# Phase 6.2 handoff

**Updated 2026-12-04 01:54 CET (laptop).** Goal-free collection done on both machines; ws queue p62_gfq trains F62t3_gf_L100_s0 (01:38), then closed loops + offline metrics; laptop idle (offered closed-loop share). Paper main.tex edited per user (P40), not committed. Table IV done (3 seeds, paper updated 19194a82). Goal-free collection running on both machines. Reviews every 15 min (user, to save usage). Table IV selection chain DONE on the laptop (s0-s2, laptop shares 4050 / 4050 each, synced). Goal-free play laptop share running (15 workers). Goal-free laptop share (E71) running, 7 workers; resume: P62_ORCH=p62g_orch P62_DIR=results/phase_6_2/gf P62_UNIT=p62g_w_ P62_JOB=scripts/v62/q62gf.sh P62_ROOT_BASE=130000 P62_MAX_LAYER=100 P62_CELLS=docs/cross_effector_wm_6_2/GF62_CELLS_laptop.json P62_BUDGET=docs/cross_effector_wm_6_2/BUDGET62_ours500.json bash scripts/v62/orch62.sh start. Resumed 18:58 after the user's pause and a reboot; sel64 lane on seed 2. **PAUSED by the user (17:54, "pause all on laptop").** Stopped: bdex-p62_sel64_lap (Table IV seed-2 selection, laptop share 2405 / 4050, pushed to the workstation at 17:54) and its 14 trial units (in-flight trials rerun on resume); watchdog cron cancelled; git sync timers left on. Resume: pull the workstation's SEL64_SEL_F62m_s2 trials (rsync -a --ignore-existing), then `bash scripts/guard/launch.sh p62_sel64_lap 2G --env opman -- bash scripts/v62/lq62_sel64.sh 14`. The workstation can keep running the laptop share from its end. Table IV seed-1 selection laptop share complete 4050 / 4050 (synced both ways 11:39); laptop chain on seed 2 since 11:36 (14 units). Thermal shed 10:58: CPU package 97 C with mean clock 1.2-1.4 GHz on two reviews -> sel64 lane relaunched with 14 units (`bash scripts/guard/launch.sh p62_sel64_lap 2G --env opman -- bash scripts/v62/lq62_sel64.sh 14`); in-flight trials rerun (no outputs lost). RESUMED 10:04 (lane relaunched, seed 1). Earlier: **PAUSED by the user (12-03 09:14, laptop: "stop all. resume later").** Laptop units stopped: bdex-p62_sel64_lap (Table IV seed-1 selection, laptop share 2738 / 4050 done, synced to the workstation 09:14), its 17 running trial units (killed mid-trial, no output written, they rerun on resume) and bdex-p62c_orch (coverage, workers were 0). Laptop watchdog cron cancelled. Git sync timers left on. Resume (laptop): `bash scripts/guard/launch.sh p62_sel64_lap 2G --env opman -- bash scripts/v62/lq62_sel64.sh 17` (resumable by file existence; first `rsync -a --ignore-existing` the workstation's SEL64_SEL_F62m_s1 trials). Workstation jobs were NOT touched by the laptop (E30). Coordination with the workstation: STATUS_62.md. Plan with numbered experiments: EXECUTION_62.md (E0-E5, 80-hour schedule from 12-01 00:00).
Decisions: DECISIONS_62.md (E1-E26). Smoke tests and runs: RUN_LOG_62.md.

## Current state
- **E3.1 coverage-driven play runs on the laptop since 12-01 00:00:11** (user; first 8 min 481 transitions, goal fallback E15 active from
  00:07): one-shot timer bdex-p62_switch runs scripts/v62/switch62.sh, which
  stops the Phase 6.1 orchestrator and data-card loop (running Phase 6.1 jobs finish their root) and starts bdex-p62c_orch
  (scripts/v62/orch62.sh -> collect62.py): all 1 206 combinations, layers of 100 up to 500, root base 70000, 18 workers, 4 roots per job
  (results/phase_6_2/cov/control.json). Log results/logs/p62c_orch.log; state results/phase_6_2/cov/state.json; switch log
  results/logs/p62_switch.log.
- **Latest watchdog (19:48)**: laptop runs the Table IV (E64/E65/E67) selection chain SEL64_SEL_F62m_s0 -> s1 -> s2 on
  docs/cross_effector_wm_6_2/SEL64_SEL_TRIALS_laptop.json (4050 trials per seed; s0 DONE 03:20, s1 running since 03:20; 14 units), 18 units. Relaunch:
  `bash scripts/guard/launch.sh p62_sel64_lap 2G --env opman -- bash scripts/v62/lq62_sel64.sh 17` (resumable); rsync the active SEL64_SEL_F62m_s<k> check dir
  to the workstation every 15 min (no deletion). PETS s0-s2 done; DP s0-s2 and PETS s0-s2 all DONE (DP s2 03:51, synced).
  Done (user, local only, 23:52): p62L_figs = scripts/v62/figs62L.py all (render-only image library -> ~/Documents/KTH/method_figs_62, provenance.jsonl; resumable, relaunch
  `bash scripts/guard/launch.sh p62L_figs 6G --env opman -- env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2 nice -n 15 python scripts/v62/figs62L.py all`).
- **Laptop GPU lane (rank62)**: Table II Spearman rho / regret / top-1, 15 models. First run OOM-killed 01:28 (all rows in memory, 8 GB cap at 733 / 1 258
  directories); rewritten 01:35 to batches of 100 directories with per-batch results in results/phase_6_2/rank/parts/bNNN.json (resumable, bounded memory),
  relaunched 01:37; **PAUSED 02:29 after batch 2 / 13** (GPU at 100 % heated the CPU to 97 C, clock 2.1 -> 1.3 GHz, Diffusion Policy lane fell to
  about 24 trials per hour; E49 B priority). **Moved to the workstation GPU at 02:34 (unit bdex-p62_rank there, 4 seed-0 models); do NOT resume it on the laptop**; the laptop's two
  batches (results/phase_6_2/rank/parts/b000-b001) stay as a cross-check. Old laptop resume command, for reference only: `bash scripts/guard/launch.sh p62L_rank 8G --env opman_gpu -- env OPLAY_DEVICE=cuda PYTHONPATH=src OMP_NUM_THREADS=2 python
  scripts/v62/rank62.py --models O62m_s0,O62m_s1,O62m_s2,F62m_s0,F62m_s1,F62m_s2,P62_l1dit_s0,P62_l1dit_s1,P62_l1dit_s2,P62_l1mlp_s0,P62_l1mlp_s1,P62_l1mlp_s2,O62_s0,O62_s1,O62_s2 --models-dir results/phase_6_2/models_ws --geo results/phase_6_2/geom61_ws.npz --out results/phase_6_2/rank --batch 100`.
  User asleep from 00:10 (keep CPU / GPU busy, resume killed jobs at once); cron watchdog 497ca404 every 5 min.
- **Laptop Table III data chain (E55, started 08:46, DONE 09:40; workstation trains F62t3_* from READY.json)**: unit bdex-p62L_tab3 runs scripts/v62/tab3chain62.sh (waits for the workstation coverage copy
  bdex-p62L_pullcov -> results/phase_6_2/cov_ws/data and for drained laptop coverage, then tab3_62 subsets / links / shards / filter, then rsync of
  results/phase_6_2/tab3/{shards,subsets,summary.json} to the workstation). Resume (every stage resumable):
  `bash scripts/guard/launch.sh p62L_tab3 12G --env opman -- bash scripts/v62/tab3chain62.sh 8`; coverage play is stopped (E55, workers 0).
- **Laptop PETS lane (E55)**: E18h1_P62_l1mlp_s1 -> s2, unit bdex-p62L_pets, 9 units; resume `bash scripts/guard/launch.sh p62L_pets 1G --env opman -- bash
  scripts/v62/lq62_pets.sh 9`. Never start two wscheck61 controllers in the same second (they race on results/phase_6_1/control.json; 09:44 PETS s1
  controller crashed that way and was relaunched 09:46).
- **Data transfer workstation -> laptop running since 10:18** (unit bdex-p61_pull_ws, scripts/v61/pull_ws61.sh, log
  results/logs/p61_pull_ws.log; resume = the same launch command): the workstation's results/phase_6_1/data (92 GB; its collection stopped
  10:00) into the laptop's results/phase_6_1/data, order rec -> branch-store metadata -> per-tick arrays -> ledger / state / snapshots
  (results/phase_6_1/ws_side). Checked first: root ids disjoint (laptop 10000-10669, workstation 50000-51261), 0 colliding job directories
  (11 256 vs 37 016), manifest.json identical; the workstation's variants.jsonl go to ws_side/variants. Link: Tailscale direct
  (`ssh yif-aloe`, key ~/.ssh/id_ed25519_yif_aloe), about 3-5 MB/s -> about 6-7 h. Workstation disk 32 GB free (99 %), laptop 194 GB before.
- **Nothing else runs.** All other experiments wait for the user's go by number, and those needing models wait for the workstation's
  final training data (E0.1).
- Frozen test set docs/cross_effector_wm_6_2/TEST62.json.

## Resume (laptop, after a reboot or power loss)
`P62_ROOT_BASE=70000 P62_MAX_LAYER=300 P62_PEER_STATE=results/phase_6_2/cov_peer/ws/state.json P62_BUDGET=docs/cross_effector_wm_6_2/BUDGET62_ours500.json bash scripts/v62/orch62.sh start`
(stop layer 300 = E46, budget mode = E37/E38; the orch62.sh default 500 is outdated, always pass these variables) -- rebuilds the state from results/phase_6_2/cov/data and the
per-root count files; a killed job loses only its unfinished roots. Pause: `touch results/phase_6_2/cov/.pause`. Never relaunch the
Phase 6.1 laptop collection (stopped on purpose by the user).

## Watchdog
Session cron (every 30 min, minutes 13 / 43) checks bdex-p62c_orch, its workers, memory, disk, GPU temperature and oomd kills, relaunches
the coverage orchestrator if needed, updates this file and RUN_LOG_62.md. Healthy = state.json running close to 18, failed_last20 near 0,
transitions_last_hour about 13-15 k (estimate; first measurement after the start).

## Next steps
1. Verify E3.1 after the switch (first jobs finished, throughput, no failures); stop rule in EXECUTION_62 E3.1.
2. Code E0.3 (pool-n / plan-seed flags, score62, rank62, dp62, fm62, sel62) when the user allows; smoke tests only.
3. On the user's go: E0.1 on the workstation, then E1 / E2 / E4 seed 0, E3.2-E3.5 as coverage layers complete.

## Open decisions (user)
- Paper text items D-P1 to D-P5 (EXECUTION_62 section 5), above all H = 1 vs the stated default H = 4.
- Whether the workstation contributes coverage workers (root base 90000) to finish E3.1 sooner.
