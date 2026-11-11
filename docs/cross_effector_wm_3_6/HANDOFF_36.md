# Phase 3.6 — Handoff (read this first after a context loss)

Updated: 2026-11-11 13:42 CET. Status: **RUNNING (hour 2 of 12; deadline 2026-11-12 00:39 CET; play 36/64, smoke dev 87 paired cells, level)**. Branch `nov_5_contact_graph_2_13`, last commit fcb5930c.

## What is running
- Play collection: units `bdex-q36_play_U` (jobs/p36_play_U_s1.txt, 4 workers) and `bdex-q36_play_G` (jobs/p36_play_G_s1.txt, 3 workers) → results/phase_3_6/play/{U,G}/s1/<ctx>/ (index.json status COMPLETE when done).
- Development: `bdex-q36_smoke_ref` (jobs/p36_smoke_a2rk_ref.txt) and `bdex-q36_smoke_ours` (jobs/p36_smoke_ours36_w32.txt), 2 workers each → results/phase_3_6/eval/smoke/<ctrl>/<id>.json.

## Resume (idempotent: finished records / sessions are skipped by file; queue state is not trusted)
```
# play (any arm): regenerate from the same list; play36 resumes a session from its index.json
scripts/guard/launch.sh q36_play_U 1G -- python scripts/guard/queue.py jobs/p36_play_U_s1.txt --parallel 4 --min-free-gb 14
scripts/guard/launch.sh q36_play_G 1G -- python scripts/guard/queue.py jobs/p36_play_G_s1.txt --parallel 3 --min-free-gb 14
# evaluation set X with controller C: the job list is rebuilt from the records on disk
python scripts/v36/jobs36.py --set smoke --ctrl ours36_w32 --chunk 3 --out jobs/p36_smoke_ours36_w32.txt && scripts/guard/launch.sh q36_smoke_ours 1G -- python scripts/guard/queue.py jobs/p36_smoke_ours36_w32.txt --parallel 2 --min-free-gb 14
# stop a queue: systemctl --user stop bdex-<unit>   (never pkill -f)
# training (after play): scripts/guard/launch.sh p36_train 7G --env opman_gpu -- bash scripts/v36/train36.sh 3000 U G
```
Keep ≤ 11 workers in total and `--min-free-gb 14`; no browser / artifact opening while jobs run.

## Next steps (in order)
1. When play completes (~14:05): train W36-U and W36-G (train36.sh), evaluate prediction (wmeval), build ours36 (W36-G) and ours36_u.
2. SMOKE36 development: a2rk_ref vs ours36_w32 (running), then ours36 / ours36_u / edge sweep / nostage / legacyfilter / rand / pddm36 / kpam36; freeze by 16:40 in PLAN §5 + SELECTIONS_FREEZE_36.json.
3. CORE36: a2rk_ref (start as soon as play frees workers), OURS after the freeze; B1/B2 on a balanced prefix.
4. CROSS_DEV36 labels under the frozen controller → selectors → CROSS_TEST36 lookup → DEPLOY36 execution; FACTORIAL36.
5. Analysis (analyze36.py), videos, report, page.
