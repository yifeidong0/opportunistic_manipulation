# Handoff: Phase 2.8 second half

Read `RESULTS.md` first; `../cross_object_2_8/RUN_LOG.md` has the full timeline.

| Item | State |
|---|---|
| Branch | `nov_1_wm_first_2_8b`; frozen method at the commit in worktree `../om_locked_v2` |
| Split | `SPLIT_V2.json` frozen; its test set is spent. `SPLIT_V2B.json` holds a second untouched set, not used yet |
| Frozen method | `FROZEN_V2.json`: world model `results/oplay28b/wm/a0` 75 %, outcome model `results/oplay28b/pom/p1` 25 % |
| Locked results | `FINAL_TABLES.json`, regenerate with `scripts/v2/final_tables.py`; report with `scripts/v2/write_report.py`; page data with `scripts/v2/page_data.py` |
| Mosaic | `results/oplay28b/mosaic/`, manifest `qualitative_manifest.json`, check `scripts/v2/check_mosaic.py` |
| Baseline on training objects | Unfinished; the queue resumes through `jobs/p2b_final_b0_train.txt` in the worktree |

Rules to keep: nothing is tuned on the first test set. A new test run needs a method frozen first (`scripts/v2/freeze.py`, `scripts/v2/run_locked.sh`) and `OPLAY_SPLIT` pointing at `SPLIT_V2B.json`. Dev comparisons need at least 150-200 paired trials (`scripts/v2/dev_goal.py`); 50-trial runs cannot see 5 points. Models trained with finer geometry need `OPLAY_NP_OBJ`, `OPLAY_NP_TOOL` and `OPLAY_K_CONTACT` set the same way at evaluation.
