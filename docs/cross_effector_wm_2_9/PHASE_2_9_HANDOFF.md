# Phase 2.9 handoff

Updated 2026-11-03 09:51 CET. **Status: closed.** All evaluation finished at 09:48; nothing is running. Read `PHASE_2_9_RESULTS.md` first (final report); the page is https://claude.ai/artifact/T8imnudU74FsyyXvoWq1PR.

Outcome in one line: bars missed (test 489/720, training 735/1008); level with Phase 2.8 within noise on the step benchmark and in fixture scenes; models trained on the new data predicted tips better but lost in closed loop, so the frozen controller keeps the Phase 2.8 models.

## Where things are

| Item | Path |
|---|---|
| Frozen controller | `docs/cross_effector_wm_2_9/FROZEN_29.json` |
| Locked evaluation code | worktree `../om_locked_29` (commit 6ec4945, FROZEN_29.json and job lists copied in) |
| Trial records | `results/oplay29/final/{A,B,C}/{ours29,ours28,rm29}`; Phase 2.8 step records `results/oplay28c/final` |
| Tables, failures | `TABLES.json` (`scripts/v2/tables29.py`), `FAILURES.json` (`scripts/v2/failures29.py`) |
| Scenes | `PANELS.json`, generator `src/opportunistic_play/envs/scenes29.py`, ranges `configs/phase29/scenes.json`, `CONFIG.md` |
| Interaction data | `results/oplay29/play/{f1,c1,f2,g,u1}` (training objects), `{dv,dc,d2}` (development objects, tests only) |
| Models | world models `results/oplay29/wm/{w1,w2,w3,wf}`; outcome models `results/oplay29/om/{o0,o1,oq,oq2}` |
| World-model error tables | `results/oplay29/wm_err/*.json`, `scripts/v2/wm_err29.py` |
| Videos | `results/oplay29/clips/{play,wm_w1,wm_wf,same}`; page copies in `artifacts/cross-effector-wm-2-9/assets` |
| Page build | `python scripts/v2/page29.py "<status>"` fills `artifacts/cross-effector-wm-2-9/template.html` from the records |

## Commands

    bash scripts/v2/resume29.sh            # play rounds, rebuilt from disk (all complete)
    cd ../om_locked_29 && python scripts/v2/pending29.py jobs/p29_eval_locked.txt jobs/p29_eval_a_rm_test.txt   # locked evaluation status (0 pending)
    python -m pytest tests/test_phase29.py # 12 tests

Queue `.done` files list killed jobs; trust only `pending29.py`, which reads outputs on disk. Only one training on the GPU at a time: simulator processes need the GPU's Vulkan device and fail to start when its memory is full.

## Not done

World-model-only, outcome-model-only, random and simulator-ranking runs of the Phase 2.9 controller; matched-data closed-loop comparison of fixture-diverse against step-only play; Panel B on all starts and tools; 3x3 mosaic of the locked runs (they ran without video). Next experiments: RESULTS, "Next experiments".
