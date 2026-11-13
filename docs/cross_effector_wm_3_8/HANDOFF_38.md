# Phase 3.8 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-13 04:30 CET. Status: **stage 4/5: full collection round running (q38_full, E first); L1-38 = results/phase_3_8/models/l1_pilot; Gate B v1 failed for L2 (L1 imagination is the better predictor, RESULTS §4.2); data curve p38_l2curve; Gate C dev prefix (72) running for flat38 + ours38 (q38_dev_v38), ours36 on all 360 dev (q38_dev_ours36); documentary clips queued (watcher → q38_playvid).** Effort ledger: RUN_LOG_38.md (top table). Runtime/fallback record: RUN_LOG_38.md "Runtime and model".

## State: stage 5+ (04:30, 7.3 h active of the ≥ 20 h program)
- Read RESULTS_38.md (§1 benchmark, §2 Gate A, §3/3b/3c collection, §4–4.6 Gate B, §5.0–5.6 Gate C) and REPORT_38.md §1 (answers 1–9). Gate A passed on count; Gate B failed for L2 (within 10 % of L1 imagination at the full budget); Gate C: every v38 arm 33–37 / 72 vs ours36 44 on the dev prefix, face strata 2–4 / 29 vs 12 / 29 for the privileged oracle ranking of the same pool.
- Running: q38_Ep (instance-coverage play, 70 contexts) → p38_after_Ep (seg38_fullEp, l1_fullEp, l2_fullEp_all_s0, then q38_dev_r4 = flat38_r4 / ours38_r4 on the prefix); q38_factorial (bare gripper × fixture, 165 trials). Nothing else pending.
- Artifacts done: 20 grid figures, 5 documentaries, WM video, cmp38 comparison video (interesting_results/308). Page builder scripts/v38/site38.py (not published yet; publish only when no bdex unit runs; the 5 documentaries exceed the artifact size budget → publish 3 and say so).
- Remaining program: round 4 result → decide; FACTORIAL38 table; final FAILURES/REPORT/HANDOFF; page; memory. Locked two thirds untouched (Gate D not reached unless round 4 clears Gate C).

## Resume (every command skips finished outputs; delete the matching jobs/*.done before relaunching a queue)
```
scripts/guard/launch.sh q38_Ep 1G -- python scripts/guard/queue.py jobs/p38_play_Ep.txt --parallel 6 --min-free-gb 14
scripts/guard/launch.sh p38_after_Ep 7G --env opman_gpu -- bash scripts/v38/after_Ep.sh
scripts/guard/launch.sh q38_factorial 1G -- python scripts/guard/queue.py jobs/p38_factorial.txt --parallel 3 --min-free-gb 14
python scripts/v38/cmp38.py --set dev --a ours36 --b flat38_r4 --ids-file docs/cross_effector_wm_3_8/PREFIX72_dev_ids.txt
python scripts/v38/failures38.py; python scripts/v38/site38.py
```
