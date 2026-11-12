# Phase 3.7 — Handoff (read first after a context loss)

Updated: 2026-11-12 05:55 CET. Allocation: 12 h from 01:25 → 13:25 CET on 2026-11-12 (RUN_LOG_37 ledger).

## State: CLOSED (05:56 CET, 2026-11-12)
- All gates negative; ours36 (Phase 3.6) remains the method of record. Read REPORT_37.md §1 (seven answers) and §3 (next steps), RESULTS_37.md for every table, FAILURES_37.md for the taxonomy.
- No bdex unit running; no queue left to resume. Records: results/phase_3_7/eval/smoke/{ours36_cf,flath2_cf,hmlp37,hdiff37} 288 each, {hmlp37_noepi,hmlp37_nocf} 48, orc37 32; play results/phase_3_7/play (DG37, 32 contexts); segments results/phase_3_7/segments/seg37.npz; models results/phase_3_7/models; analysis JSONs results/phase_3_7/analysis.
- Page: results/phase_3_7/artifact/page.html (scripts/v37/site37.py); artifact https://claude.ai/artifact/YRS5gvGK4sL54aQtYqjS6g (v1).

## If something must be re-run (every command skips finished outputs)
```
scripts/guard/launch.sh q37_s288 1G -- python scripts/guard/queue.py jobs/p37_s288_all.txt --parallel 9 --min-free-gb 14
python scripts/v37/cmp37.py --set smoke --a ours36 --b hmlp37 --ids jobs/p37_smoke288_ids.txt
python scripts/v37/failures37.py --ids jobs/p37_smoke288_ids.txt
python scripts/v37/site37.py
```
