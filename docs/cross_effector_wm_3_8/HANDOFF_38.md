# Phase 3.8 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-13 20:50 CET. Status: **results final on one evaluation seed, pages published; seed-1 replicate of the decisive comparison running (q38_s1).**

## State (20:50, ledger ≈ 19.0 h active of the ≥ 20 h program; started 2026-11-12 21:15)
- Results final on seed 0: RESULTS §5.9 (hierarchy 214, flat 210), §5.10b (hyb38 231 = promoted ours38), §5.10c (hyb38_w36 229), §5.11c (ours38b_s 243 = ours36 243; ours38b_all_s 239), §4.9 Gate B audit closed (verdict unchanged), §4.8 wm38b models, §3d fixture-leaning play. REPORT_38.md answers 1–10 and §3 closure written.
- Pages PUBLISHED 20:44: main https://claude.ai/artifact/J2KtTQKHiYzZVdW2b545Ve (v5, 253.9 MB: key table, mosaic, 2×3 overview, cmp38hyb, cmp38b, WM video, one documentary, all tables) and companion https://claude.ai/artifact/UM95kFXwCV486K8acctTwd (v5, 209.4 MB: 20 grids, three documentaries). URLs in ARTIFACT_URLS_38.json. Fifth documentary (E_T5-O7-none-g0) only in interesting_results/308 (size limit).
- LOCKED38 (673) untouched; Gate D not run (needs the user's decision — it would spend the untouched test).

## Running
- q38_s1 (10 workers, 20:44): seed-1 replicate on all 360 dev trials of ours36 and ours38b_s (interleaved, first) then hyb38 → results/phase_3_8/eval/dev_s1/<ctrl>; ≈ 3.3 h. Analysis: `python scripts/v38/cmp38.py --set dev_s1 --a ours36 --b ours38b_s` and `python scripts/v38/seeds38.py --a ours36 --b ours38b_s` (two-seed, trial-level sign test + bootstrap CI); same for hyb38. Then RESULTS §5.12, REPORT answers 6 / 10, page key table (add seed-1 column) and republish the main page html only (assets unchanged).

## Resume (every command skips finished outputs; delete the matching jobs/*.done before relaunching a queue)
```
scripts/guard/launch.sh q38_s1 1G -- python scripts/guard/queue.py jobs/p38_dev_s1.txt --parallel 10 --min-free-gb 14
python scripts/v38/seeds38.py --a ours36 --b ours38b_s --json results/phase_3_8/analysis/seeds_ours36_ours38b_s.json
python scripts/v38/failures38.py; python scripts/v38/site38.py; python scripts/v38/site38.py media
```
(eval jobs regenerate with the inline generator in the 17:48 RUN_LOG entry or `python scripts/v38/jobs38.py --set dev --ctrls ours38b_s ours38b_all_s --chunk 3`.)

## Remaining
1. Seed-1 results → RESULTS §5.12, REPORT answers 6 / 10 and status, HANDOFF, memory; page html republish (main page file only).
2. Decision for the user: Gate D (one evaluation of the frozen ours36, hyb38 and ours38b_s on LOCKED38).
