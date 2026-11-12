# Phase 3.8 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-12 22:00 CET. Status: **stage 3 (collection): pilot q38_pilot running (jobs/p38_play_pilot.txt, 80 jobs, 9 workers, ≈ 30 min); Gate A passed on count (RESULTS §2); next: seg38 → L1/L2 training (macro38.py to write).** Effort ledger: RUN_LOG_38.md (top table). Runtime/fallback record: RUN_LOG_38.md "Runtime and model".

## State
- PLAN frozen 21:24; FULL38/SMOKE38_DEV/LOCKED38 written. Gate A rounds v0/v1 in results/phase_3_8/probe/gateA_v0, gateA_v1 (RUN_LOG 22:00); v2 running into results/phase_3_8/probe/gateA.
- Code: src/opportunistic_play/phase38/{prims38,exec38,roots38}.py, scripts/v38/{manifest38,probe38}.py.

## Resume
1. Read RUN_LOG_38.md (ledger + last entry), PLAN_38.md (frozen hypotheses/gates), METHOD_38.md, RESULTS_38.md.
2. `systemctl --user list-units 'bdex-*'` to see running queues; each queue's job file is named in the RUN_LOG entry that launched it; every queue command below is idempotent (skips finished outputs on disk).
3. Resume commands (all per-scene resumable from index.json; delete the matching jobs/*.done first):
```
scripts/guard/launch.sh q38_pilot 1G -- python scripts/guard/queue.py jobs/p38_play_pilot.txt --parallel 9 --min-free-gb 14
scripts/guard/launch.sh q38_gateA 1G -- python scripts/guard/queue.py jobs/p38_gateA.txt --parallel 6 --min-free-gb 14
```
