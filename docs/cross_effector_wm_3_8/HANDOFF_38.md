# Phase 3.8 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-13 00:35 CET. Status: **stage 4/5: full collection round running (q38_full, E first); L1-38 = results/phase_3_8/models/l1_pilot; Gate B v1 failed for L2 (L1 imagination is the better predictor, RESULTS §4.2); data curve p38_l2curve; Gate C dev prefix (72) running for flat38 + ours38 (q38_dev_v38), ours36 on all 360 dev (q38_dev_ours36); documentary clips queued (watcher → q38_playvid).** Effort ledger: RUN_LOG_38.md (top table). Runtime/fallback record: RUN_LOG_38.md "Runtime and model".

## State
- PLAN frozen 21:24; FULL38/SMOKE38_DEV/LOCKED38 written. Gate A rounds v0/v1 in results/phase_3_8/probe/gateA_v0, gateA_v1 (RUN_LOG 22:00); v2 running into results/phase_3_8/probe/gateA.
- Code: src/opportunistic_play/phase38/{prims38,exec38,roots38}.py, scripts/v38/{manifest38,probe38}.py.

## Resume
1. Read RUN_LOG_38.md (ledger + last entry), PLAN_38.md (frozen hypotheses/gates), METHOD_38.md, RESULTS_38.md.
2. `systemctl --user list-units 'bdex-*'` to see running queues; each queue's job file is named in the RUN_LOG entry that launched it; every queue command below is idempotent (skips finished outputs on disk).
3. Resume commands (all per-scene resumable from index.json; delete the matching jobs/*.done first):
```
scripts/guard/launch.sh q38_full 1G -- python scripts/guard/queue.py jobs/p38_play_full.txt --parallel 7 --min-free-gb 14
scripts/guard/launch.sh p38_gpu_pilot 7G --env opman_gpu -- bash scripts/v38/gpu_pilot.sh     # idempotent: skips existing models
scripts/guard/launch.sh p38_l2diag 4G --env opman_gpu -- bash scripts/v38/gateB_diag.sh
scripts/guard/launch.sh q38_dev_ours36 1G -- python scripts/guard/queue.py jobs/p38_dev_ours36.txt --parallel 3 --min-free-gb 14
scripts/guard/launch.sh q38_dev_v38 1G -- python scripts/guard/queue.py jobs/p38_dev_v38_prefix.txt --parallel 2 --min-free-gb 14   # rebuild with scripts/v38/jobs38.py --set dev --ctrls flat38 ours38 --chunk 3 --prefix 72
scripts/guard/launch.sh q38_playvid 1G -- python scripts/guard/queue.py jobs/p38_playvid.txt --parallel 3 --min-free-gb 14
scripts/guard/launch.sh q38_gateA 1G -- python scripts/guard/queue.py jobs/p38_gateA.txt --parallel 6 --min-free-gb 14
```
