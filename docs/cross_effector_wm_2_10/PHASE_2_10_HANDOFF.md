# Phase 2.10 handoff

Updated 2026-11-04 10:55 CET. **Status: final; benchmark v2 re-run PAUSED at 13:44 by the user to start Phase 2.11** (ours_hold 1,127/1,440, base29 1,120/1,440 trials on disk; videos re-rendered and page republished 11:30). To resume, run the jobs.py + queue lines below (only missing trials run); then tables, v2 videos, page and `interesting_results/210/` refresh. Official result locked 05:02 (frozen controller 835/1,378, 60.6 %); iterative re-run with hold 860/1,378 (62.4 %); post-hoc 400-tick run of hold 923/1,378 (67.0 %). Follow-up from the user's 10:00 review (DECISIONS 42): the goal position is now a ring rendered in the scene and the same-trial reels carry the orientation sidebar (code done, single-episode tests checked, page videos not yet re-rendered); benchmark v2 manifests with goals clear of fixtures are generated (`MANIFEST_official_v2.json`, `MANIFEST_dev_v2.json`). **Approved 10:50 (DECISIONS 43): videos first, then the v2 re-run (ours_hold + base29, 500 ticks), chained in one resumable script.** Resume after a crash (re-renders only missing videos, then rebuilds the evaluation job list from trial files on disk):

    scripts/guard/launch.sh x210_redo 4G -- bash scripts/v210/redo_videos.sh
    # if the videos are done and only the evaluation needs resuming:
    python scripts/v210/jobs.py --ctrl ours_hold base29 --manifest official_v2 --max-actions 500 --name v2 --snap frozen --interleave
    rm -f jobs/p210_v2.txt.done; scripts/guard/launch.sh q210_v2 1G -- python scripts/guard/queue.py jobs/p210_v2.txt --parallel 12 --global-prefix p210 --min-free-gb 8
    # records: results/oplay210/eval/<ctrl>/official_v2_t500/<id>.json; after it: tables, v2 videos, page update

## Where things are

| Item | Path |
|---|---|
| Instruction | `PHASE_2_10_CLAUDE.md` |
| Splits (frozen) | `SPLITS_210.json` (`scripts/v210/make_splits.py`) |
| Trial manifests (frozen) | `MANIFEST_dev.json` (360), `MANIFEST_official.json` (1,440) — `scripts/v210/make_manifest.py` |
| Controllers (append-only; never edit an existing entry) | `CONTROLLERS.json` |
| Code | `src/opportunistic_play/bench210/` (fixtures210, goals210, eval210, transfer210), `planning/mpc210.py`, `play/play210.py`, `models/train28.py` (`--init`, `--tools`, `--ev210`, `--max-ticks-per`) |
| Source snapshots used by jobs | `results/oplay210/snap/<tag>/src` (`scripts/v210/snap.sh <tag>`) |
| Trial records | `results/oplay210/eval/<controller>/<manifest>/<trial id>.json` (one atomic file per trial) |
| Play data (RQ2) | `results/oplay210/play/{A1,B1,C1,D1}/<object>/042_adjustable_wrench/ds`, validation `results/oplay210/play/val7` |
| Transfer archive | `results/oplay210/lib/archive.npz` (`scripts/v210/build_archive.py`) |
| Tests | `python -m pytest tests/test_phase210.py` (8 pass) |

## Resume after a crash or reboot (everything is rebuilt from files on disk)

    cd ~/Documents/KTH/git/opportunistic_manipulation; source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman
    # evaluation: rebuild the job list from trial files missing on disk, then queue it
    python scripts/v210/jobs.py --ctrl base29 tw twm fs twmf --manifest dev --name dev1 --snap s1
    scripts/guard/launch.sh q210_dev1 1G -- python scripts/guard/queue.py jobs/p210_dev1.txt --parallel 14 --global-prefix p210 --min-free-gb 5
    # play: each job resumes from its index.json and stops at its budget
    scripts/guard/launch.sh q210_play1 1G -- python scripts/guard/queue.py jobs/p210_play_s1.txt --parallel 16 --global-prefix p210 --min-free-gb 5

Queue `.done` files list killed jobs as done: `jobs.py` deletes the `.done` file and lists only trials without a file, so re-running it is always safe. A trial interrupted mid-run is simply run again.

## Official evaluation (after the freeze)

    # resume after a crash: lists only trials missing on disk
    python scripts/v210/jobs.py --ctrl ours base29 --manifest official --name official --snap frozen --interleave
    python scripts/v210/jobs_legacy.py --ctrl ours --snap frozen
    scripts/guard/launch.sh q210_official 1G -- python scripts/guard/queue.py jobs/p210_official.txt --parallel 16 --global-prefix p210 --min-free-gb 6
    scripts/guard/launch.sh q210_legacy 1G -- python scripts/guard/queue.py jobs/p210_legacy_ours.txt --parallel 16 --global-prefix p210 --min-free-gb 6
    # tables
    python scripts/v210/tables210.py --ctrl ours base29 --ref base29 --out docs/cross_effector_wm_2_10/TABLES_210.json

## After the official run

    bash scripts/v210/post_official.sh        # waits for the official run, queues no-fixture pairs and a second seed, renders all videos (re-run safe)
    bash scripts/v210/posthoc.sh              # post-hoc dev runs: 400-tick budget, 48 proposals, re-run of the frozen controller (determinism check)
    python scripts/v210/report210.py > results/oplay210/report_numbers.json   # every number of the report
    python scripts/v210/failures_report.py    # FAILURES_210.json and tables
    bash scripts/v210/assets210.sh && python scripts/v210/page210.py "<status>"   # page and compressed videos in artifacts/cross-effector-wm-2-10

Memory: loading all official records with their per-tick logs takes several GB; use `summary.load(..., light=True)` unless the logs are needed (systemd-oomd killed three jobs at 05:04-05:07 before this was fixed).

## Running before the freeze (history)

- Development panel, controllers base29, tw, twm, fs, twmf (`jobs/p210_dev1.txt`).
- RQ2 play arms A-D seed 1 and validation set (`jobs/p210_play_s1.txt`).
