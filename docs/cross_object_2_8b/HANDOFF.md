# Phase 2.8 is closed (2026-11-02)

All evaluations finished. Final report: `RESULTS.md`. Page: https://claude.ai/artifact/QTjhE68M2VAEtU4GG177EQ. Test 501/720 (69.6 %), training 757/1008 (75.1 %), bar 80 % missed. Next ideas are in the report. The sections below are history.

# Read this first: closing Phase 2.8 (written 2026-11-02 10:40)

The user removed nine objects from photos, merged the two test sets and asked for everything to be rerun, then Phase 2.8 closed.

- Split: `SPLIT_V3.json`: 21 training, 15 test (8 first set, 7 second held-out set), 3 development. Removed list inside it.
- Models: `results/oplay28c/wm/a` (settings of a0) and `results/oplay28c/pom/p` (settings of p1), retrained on retained objects only. Planner unchanged: `FROZEN_V3.json`.
- Filtered data: `results/oplay28c/play/a`, `results/oplay28c/practice/r1` (symlinks; raw data untouched).
- Evaluation runs from worktree `../om_locked_v2` (source commit f3ed1ac, same as the earlier locked runs) so source edits cannot reach cells.
- Methods: ours, world model only (`w`), outcome model only (`p`), random (`rand`), simulator (`sim`), Phase 2.7 (`b0`) on all 120 test cells; ours and `b0` on 168 training cells; `h`, `w`, `p` on the development suite; stress probes; regret. `b0` test cells of the 8 old objects are reused by symlink.

- The user asked for two overall videos: clean, and one with measured contact forces (robot on object, step on object, value in N). `eval28.contact_log` records them per tick; finished cells of a first pass without it sit in `final/ours_firstpass` (39 cells, identical outcomes checked on the first two) and are not counted.

## After any stop, crash or reboot

    bash scripts/v2/resume_v3.sh          # rebuilds the queue from eval.json files on disk, starts it
    cd ../om_locked_v2 && python scripts/v2/pending_v3.py   # progress per group

Queue `.done` files also list killed cells, so never trust them. `pending_v3.py` checks the files. To stop on purpose: `bash scripts/v2/pause_v3.sh`.

## When pending is 0

1. `scripts/guard/launch.sh p3_finish 8G -- bash scripts/v2/finish_v3.sh`: tables, mosaic, check, page data, clips.
2. Write `artifacts/cross-object-2-8/data/text.json` (`lists`: takes, fails, limits, next; `neg`: text) from measured results only.
3. Rewrite `docs/cross_object_2_8b/RESULTS.md` from the new tables. Old 10-object and 25-object numbers stay in `FINAL_TABLES_V2.json` and one footer line of the page.
4. Publish `artifacts/cross-object-2-8/index.html` to https://claude.ai/artifact/QTjhE68M2VAEtU4GG177EQ with `capabilities: {}` (the removal marks are gone) and the `files` map: data/v3.json, data/text.json, assets/mosaic/overall_3x3.mp4, overall_3x3_forces.mp4, panel_0..8.mp4, assets/videos/v3_*.mp4. The page in the repo is the new one; the published page is still the old one.
5. Report in Chinese. Mark Phase 2.8 closed in this file and in memory.

Label in reports: the 8 first-set objects are previously evaluated, the 7 second-set objects were never run before; report both. The nine removals were manual, and per-object results were visible elsewhere on the page.

---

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
