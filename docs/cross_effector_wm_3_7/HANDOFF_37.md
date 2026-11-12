# Phase 3.7 — Handoff (read first after a context loss)

Updated: 2026-11-12 01:48 CET. Allocation: 12 h from 01:25 → 13:25 CET on 2026-11-12 (RUN_LOG_37 ledger).

## State
- Running: q37_dg_play (DG37 collection, 5 workers, jobs/p37_play_DG.txt → results/phase_3_7/play/DG/s1/<ctx>), q37_p48_flat (ours36_cf + flath2_cf on jobs/p37_prefix48_ids.txt), p37_gateB4 (GPU: v1 macro models + gateB_v1.json).
- Done: seg37 dataset, Gate B v0 (failed), controller smoke runs.
- Next: read gateB_v1.json → pick the L2 for hmlp37/hdiff37 by the primary metric → launch their 48-prefix queues → paired tables → decide 288 expansion; DG37 → seg37 rebuild incl. DG → matched retraining U+GR vs U+DG.

## Resume (every command skips finished outputs)
```
scripts/guard/launch.sh q37_dg_play 1G -- python scripts/guard/queue.py jobs/p37_play_DG.txt --parallel 5 --min-free-gb 14
scripts/guard/launch.sh p37_gateB4 7G --env opman_gpu -- bash scripts/v37/gateB2.sh          # v1 models + gateB_v1.json
python scripts/v37/jobs37.py --set smoke --ctrl <ctrl> --ids-file jobs/p37_prefix48_ids.txt --chunk 3 --out jobs/p37_p48_<ctrl>.txt && scripts/guard/launch.sh q37_p48_<ctrl> 1G -- python scripts/guard/queue.py jobs/p37_p48_<ctrl>.txt --parallel 6 --min-free-gb 14
python scripts/v37/seg37.py            # rebuild segments (add DG when its sessions are COMPLETE: edit ARMS)
```
