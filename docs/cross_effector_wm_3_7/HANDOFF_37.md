# Phase 3.7 — Handoff (read first after a context loss)

Updated: 2026-11-12 02:38 CET. Allocation: 12 h from 01:25 → 13:25 CET on 2026-11-12 (RUN_LOG_37 ledger).

## State
- Gate B failed (three model rounds; RESULTS §3, §5, figure results/phase_3_7/figures/gateB_scatter.png). Gate C on the 48 prefix: not promoted (RESULTS §4).
- Running: q37_dg_play (DG37, last contexts), q37_s288_a2 (4 workers) [+ q37_s288_b (5) after DG] on jobs/p37_s288_all.txt = the four arms on the remaining 240 SMOKE36 ids + hmlp37_noepi / hmlp37_nocf on the prefix; q37_orc (2 workers) = privileged oracle orc37 on the 32 face-change prefix ids (jobs/p37_orc37.txt); after DG: seg37 rebuild, gr37.py, p37_gateB7 (U+GR vs U+DG matched macro models → gateB_dg.json).
- Prepared, not rendered: comparison video plan results/phase_3_7/videos/cmp37 (jobs/p36v_cmp37.txt, 10 render jobs; launch when workers are free: scripts/guard/launch.sh q37_vid 1G -- python scripts/guard/queue.py jobs/p36v_cmp37.txt --parallel 3 --min-free-gb 14; then bash results/phase_3_7/videos/cmp37/compare_concat.sh).
- Then: cmp37 tables on 288 (scripts/v37/cmp37.py --set smoke --a ours36 --b <ctrl>), failures37.py --ids jobs/p37_smoke288_ids.txt, report answers 1–7, page (scripts/v37/site37.py to write), interesting_results/307, publish when idle.

## Resume (every command skips finished outputs)
```
scripts/guard/launch.sh q37_dg_play 1G -- python scripts/guard/queue.py jobs/p37_play_DG.txt --parallel 5 --min-free-gb 14
scripts/guard/launch.sh q37_s288 1G -- python scripts/guard/queue.py jobs/p37_s288_all.txt --parallel 9 --min-free-gb 14
scripts/guard/launch.sh q37_orc 1G -- python scripts/guard/queue.py jobs/p37_orc37.txt --parallel 2 --min-free-gb 14
python scripts/v37/seg37.py && python scripts/v37/gr37.py && scripts/guard/launch.sh p37_gateB7 7G --env opman_gpu -- bash scripts/v37/gateB5.sh
```
