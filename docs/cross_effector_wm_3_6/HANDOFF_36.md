# Phase 3.6 — Handoff (read this first after a context loss)

Updated: 2026-11-12 01:19 CET — **Phase 3.6 CLOSED** (original run 23:00 on 11-11; §13 GR extension done 2026-11-12 01:19; see REPORT §9–§10). Nothing is running or pending. Continuation is Phase 3.7 (docs/cross_effector_wm_3_7/). The resume blocks below are kept for reproduction only.

## §13 extension (GR) — resume commands
```
# collection (32 contexts, resumable per session; a killed scene is repeated):
scripts/guard/launch.sh q36_gr_play 1G -- python scripts/guard/queue.py jobs/p36_play_GR.txt --parallel 5 --min-free-gb 14
# gates on the smoke outputs: python scripts/v36/test_gr36.py results/phase_3_6/play/GR_smoke/s1/*/ results/phase_3_6/play/GR_smoke2/s1/*/
# diagnostics: python scripts/v36/gr36.py
# training (after all 32 GR sessions are COMPLETE): scripts/guard/launch.sh p36_train_gr 7G --env opman_gpu -- bash scripts/v36/train36.sh 3000 GR
# then: pin sha of results/phase_3_6/models/w36_GR into CONTROLLERS_36.json ours36_gr.wm_sha_expected and SELECTIONS_FREEZE_36.json
# model diagnostics: WMEVAL_ONLY=W32,W36u,W36g,W36gr WMEVAL_OUT=wmeval36_gr.json scripts/guard/launch.sh p36_wmeval_gr 6G --env opman_gpu -- env OPLAY_DEVICE=cuda python scripts/v36/wmeval36.py
# paired evaluation: python scripts/v36/jobs36.py --set smoke --ctrl ours36_gr --chunk 3 --out jobs/p36_smoke_ours36_gr.txt
#                    python scripts/v36/jobs36.py --set core --ctrl ours36_gr --chunk 3 --ids $(ls results/phase_3_6/eval/core/ours36 | sed 's/.json//') --out jobs/p36_core_ours36_gr.txt
```

## Resume after power loss (as of 16:40)
```
# 1. controller frozen: nothing to redo. 2. rebuild remaining lists from disk and relaunch (every list skips finished outputs):
python scripts/v36/jobs36.py --set core --ctrl ours36 --chunk 3 --out jobs/p36_core_ours36.txt && scripts/guard/launch.sh q36_core_ours36 1G -- python scripts/guard/queue.py jobs/p36_core_ours36.txt --parallel 4 --min-free-gb 14
python scripts/v36/jobs36.py --set core --ctrl a2rk_ref --chunk 3 --out jobs/p36_core_a2rk_ref.txt && scripts/guard/launch.sh q36_core_ref 1G -- python scripts/guard/queue.py jobs/p36_core_a2rk_ref.txt --parallel 2 --min-free-gb 14
python scripts/v36/jobs36.py --set cross_dev --ctrl ours36 --chunk 3 --ids $(cat jobs/p36_crossdev64_ids.txt) --out jobs/p36_crossdev64_ours36.txt && scripts/guard/launch.sh q36_crossdev64 1G -- python scripts/guard/queue.py jobs/p36_crossdev64_ours36.txt --parallel 3 --min-free-gb 14
python scripts/v36/jobs36_sel.py wmfeat --set cross_dev --ctrl ours36 --chunk 4 --ids $(cat jobs/p36_crossdev64_groups.txt) --out jobs/p36_wf_dev64.txt && scripts/guard/launch.sh q36_wf_dev64 1G -- python scripts/guard/queue.py jobs/p36_wf_dev64.txt --parallel 1 --min-free-gb 14
for c in kpam36 ours36_rand ours36_u ours36_e0 ours36_legacyfilter; do python scripts/v36/jobs36.py --set smoke --ctrl $c --chunk 3 --out jobs/p36_smoke_$c.txt; done
python scripts/v36/jobs36.py --set core --ctrl kpam36 --chunk 3 --ids $(cat jobs/p36_core_prefix_ids.txt) --out jobs/p36_core_kpam36.txt
python scripts/v36/jobs36.py --set core --ctrl pddm36 --chunk 1 --ids $(cat jobs/p36_core_prefix_ids.txt) --out jobs/p36_core_pddm36.txt && head -20 jobs/p36_core_pddm36.txt > jobs/p36_core_pddm36_20.txt
python scripts/v36/jobs36.py --set core --ctrl ours36_w32 --chunk 3 --ids $(cat jobs/p36_core_subset_ids.txt) --out jobs/p36_core_ours36_w32.txt
python scripts/v36/jobs36.py --set cross_test --ctrl ours36 --chunk 3 --ids $(cat jobs/p36_crosstest32_ids.txt) --out jobs/p36_crosstest32_ours36.txt
python scripts/v36/jobs36.py --set factorial --ctrl ours36 --chunk 3 --ids $(cat jobs/p36_factorial72_ids.txt) --out jobs/p36_factorial72_ours36.txt
python scripts/v36/jobs36_sel.py wmfeat --set cross_test --ctrl ours36 --chunk 4 --ids $(cat jobs/p36_crosstest32_groups.txt) --out jobs/p36_wf_test32.txt
rm -f results/phase_3_6/chain/*.launched && scripts/guard/launch.sh q36_chain 1G -- bash scripts/v36/chain36.sh
```

## What is running
- Play collection: complete (U 426,807 / G 437,632 charged ticks, 32 sessions each) under results/phase_3_6/play/{U,G}/s1/<ctx>/.
- Development (SMOKE36): a2rk_ref and ours36_w32 complete (288 each); running: ours36, ours36_u (3 workers each), ours36_nostage / ours36_legacyfilter / ours36_e0 (1 each). CORE36: `bdex-q36_core_ref` (jobs/p36_core_a2rk_ref.txt, 2 workers). Models: results/phase_3_6/models/w36_{U,G} (hashes pinned in CONTROLLERS_36.json; wmeval in results/phase_3_6/analysis/wmeval36.json).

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
