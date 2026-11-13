# Phase 3.8 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-13 22:59 CET. Status: **seed-1 replicate of ours36 vs ours38b_s FINAL (RESULTS §5.12: 236 vs 243, pooled +1.0 pp [−1.7, +3.8] — level); hyb38 seed 1 still running in q38_s1; diagnostic D1 (privileged route ranking) running in q38_orc; pages published (seed 0 only so far).**

## State (22:53; ledger in RUN_LOG_38.md; started 2026-11-12 21:15)
- Seed 1 (22:51): ours36 236 / 360, ours38b_s 243 / 360 (21 / 28 discordant, p 0.392); two-seed pooled +1.0 pp [−1.7, +3.8], face 66 vs 66 trial-seeds; RESULTS §5.12 and REPORT answer 10 updated. Exploratory: object losses 78 vs 59 over both seeds (sign p 0.038).
- Results final on seed 0: RESULTS §5.9 (hierarchy 214, flat 210), §5.10b (hyb38 231 = promoted ours38), §5.10c (hyb38_w36 229), §5.11c (ours38b_s 243 = ours36 243; ours38b_all_s 239), §4.9 Gate B audit closed (verdict unchanged), §4.8 wm38b models, §3d fixture-leaning play. REPORT_38.md answers 1–10 and §3 closure written.
- Pages PUBLISHED 20:44: main https://claude.ai/artifact/J2KtTQKHiYzZVdW2b545Ve (v5, 253.9 MB: key table, mosaic, 2×3 overview, cmp38hyb, cmp38b, WM video, one documentary, all tables) and companion https://claude.ai/artifact/UM95kFXwCV486K8acctTwd (v5, 209.4 MB: 20 grids, three documentaries). URLs in ARTIFACT_URLS_38.json. Fifth documentary (E_T5-O7-none-g0) only in interesting_results/308 (size limit).
- LOCKED38 (673) untouched; Gate D not run (needs the user's decision — it would spend the untouched test).

## Running
- q38_s1 (10 workers, 20:44): seed-1 replicate on all 360 dev trials of ours36 and ours38b_s (DONE 22:51) then hyb38 (86 / 360 at 22:51; watcher b5et2irps runs cmp38 hyb38-vs-ours38b_s, ours36-vs-hyb38 and seeds38 for both when 360 exist) → results/phase_3_8/eval/dev_s1/<ctrl>; ≈ 3.3 h. Analysis: `python scripts/v38/cmp38.py --set dev_s1 --a ours36 --b ours38b_s` and `python scripts/v38/seeds38.py --a ours36 --b ours38b_s` (two-seed, trial-level sign test + bootstrap CI); same for hyb38. Then RESULTS §5.12, REPORT answers 6 / 10, page key table (add seed-1 column) and republish the main page html only (assets unchanged).

## Resume (every command skips finished outputs; delete the matching jobs/*.done before relaunching a queue)
```
scripts/guard/launch.sh q38_orc 1G -- python scripts/guard/queue.py jobs/p38_dev_orcroute.txt --parallel 1 --min-free-gb 14   # D1; raise to --parallel 10 once q38_s1 is idle
scripts/guard/launch.sh q38_s1 1G -- python scripts/guard/queue.py jobs/p38_dev_s1.txt --parallel 10 --min-free-gb 14
python scripts/v38/seeds38.py --a ours36 --b ours38b_s --json results/phase_3_8/analysis/seeds_ours36_ours38b_s.json
python scripts/v38/failures38.py; python scripts/v38/site38.py; python scripts/v38/site38.py media
```
(eval jobs regenerate with the inline generator in the 17:48 RUN_LOG entry or `python scripts/v38/jobs38.py --set dev --ctrls ours38b_s ours38b_all_s --chunk 3`.)

## Running (D1, since 22:59)
- q38_orc: pre-registered privileged diagnostic D1 (PLAN_38.md, RESULTS §5.14 when done) — hyb38b_orc (= ours38b_s with route ranking by simulator rollout) on the 121 dev face trials (FACE121_dev_ids.txt), 41 jobs × 3 trials, 1 worker while q38_s1 runs → results/phase_3_8/eval/dev/hyb38b_orc. Analysis: `python scripts/v38/cmp38.py --set dev --a ours38b_s --b hyb38b_orc` (face strata) and `python scripts/v38/routes38.py --ctrls hyb38b_orc ours38b_s`.

## Remaining
1. hyb38 seed-1 rows → RESULTS §5.12 (two-seed hyb38 vs ours38b_s and ours36 vs hyb38), REPORT answers 6 / 10; page key table with the seed-1 column and republish the main page html only (assets unchanged); memory.
2. D1 result → RESULTS §5.14, REPORT next steps (decision rule in PLAN_38.md D1).
3. Decision for the user: Gate D (one evaluation of the frozen ours36, hyb38 and ours38b_s on LOCKED38).
