# Phase 6.2 handoff

**Updated 2026-12-01 02:24 CET (laptop).** Plan with numbered experiments: EXECUTION_62.md (E0-E5, 80-hour schedule from 12-01 00:00).
Decisions: DECISIONS_62.md (E1-E15). Smoke tests and runs: RUN_LOG_62.md.

## Current state
- **E3.1 coverage-driven play runs on the laptop since 12-01 00:00:11** (user; first 8 min 481 transitions, goal fallback E15 active from
  00:07): one-shot timer bdex-p62_switch runs scripts/v62/switch62.sh, which
  stops the Phase 6.1 orchestrator and data-card loop (running Phase 6.1 jobs finish their root) and starts bdex-p62c_orch
  (scripts/v62/orch62.sh -> collect62.py): all 1 206 combinations, layers of 100 up to 500, root base 70000, 18 workers, 4 roots per job
  (results/phase_6_2/cov/control.json). Log results/logs/p62c_orch.log; state results/phase_6_2/cov/state.json; switch log
  results/logs/p62_switch.log.
- **Latest watchdog (02:24)**: healthy. 12-18 coverage workers (refilling after a batch of finished jobs), 21 749 transitions (632 of 1 206
  combinations started, layer 100 in progress), 9 742 in the last hour, no failed jobs, no oomd kills, memory 7.0 GB, disk 78 GB free,
  GPU 75 C idle. Roots: DONE 2 462, NO_ROOT 54, NO_GOAL 11, NO_GOAL_RULE 32 (547 goal fallbacks). Git: the 00:00 and 02:00 syncs held
  4 workstation commits for review (collect61.py DW12, gitsync61.sh retry, DECISIONS_61); none touches the coverage code, merged by hand
  (origin preferred) and pushed at 02:23. Projection unchanged: layer 100 at about T0 + 12.5 h, layer 400 at about T0 + 50 h, layer 500
  at about T0 + 63 h (stop rule T0 + 56 h -> layer 400 unless the user decides otherwise).
- **Nothing else runs.** All other experiments wait for the user's go by number, and those needing models wait for the workstation's
  final training data (E0.1).
- Frozen test set docs/cross_effector_wm_6_2/TEST62.json.

## Resume (laptop, after a reboot or power loss)
`P62_ROOT_BASE=70000 P62_MAX_LAYER=500 bash scripts/v62/orch62.sh start` -- rebuilds the state from results/phase_6_2/cov/data and the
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
