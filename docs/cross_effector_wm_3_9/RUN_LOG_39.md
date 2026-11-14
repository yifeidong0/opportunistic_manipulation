# Phase 3.9 — Run log and effort ledger (updated in place)

## Effort accounting
| quantity | value | note |
|---|---|---|
| instructions received | 2026-11-14 ≈ 00:30 CET | CLAUDE_INSTRUCTIONS_39.md; "at least 11 hours" |
| active work start | 2026-11-14 00:31 CET (planning overlapped with the end of Phase 3.8) | |
| active work so far | 1.1 h (01:35) | counted only while working; queue waits not counted |
| minimum (11 h) reached | no | |

## Entries
## 2026-11-14 00:31–00:55 — planning and setup
- Code audit by a search agent (00:40): object/tool density 300 for every asset (density table path wrong); tick-model training without fixture yaw (inference uses it); no physics randomization; grasp transform is a model input (new grasps representable); no earlier grasp optimization, only selection.
- PLAN_39.md written before any run. dr39.py; eval36/eval38 patched (default off; atomic replace after compile check; Phase 3.8 D2 jobs unaffected).
- CATALOG_39 built (guarded, 1 worker): 233 grasps on 20 core tools. FULL39 built: 521 trials, DEV39 180, LOCKED39 341.
- play39 smoke (1 scene, 2,315 ticks, wood block @ scale 1.12, density 193, 5 face changes): phys recorded per scene; L1 --nfix 1 GPU smoke (20 steps) fine.
- Eval smoke of ours38b_s on two DEV39 trials launched (00:55).
## 2026-11-14 01:00–01:35 — queue launched; D2 decides the H1 tests
- 01:00 q39_main (1 worker) → 01:32 q39_main2 (10 workers) after Phase 3.8 D2 drained. Queue: 93 P39 play jobs, 20 grasp-capability jobs (k = 12 states per tool), 120 DEV39 baseline jobs (ours38b_s, ours36), then 120 H1-variant jobs, then TRAIN39 generation. Watcher starts after_P39.sh when all play jobs are done.
- Smoke results: eval on FULL39 works (records carry phys, scaled names, G39 grasps); graspcap on the knife (1 state × 12 grasps, ≈ 10 s each) separates grasps (progress 0.00–0.55).
- D2 (Phase 3.8, RESULTS_38 §5.15) → H1 variants hyb39_top99, hyb39_sig10 (CONTROLLERS_39.json). eval38 hooks added (CONTROLLERS_39 merge, grasp_policy opt39, n_top, l2_root; defaults unchanged).

