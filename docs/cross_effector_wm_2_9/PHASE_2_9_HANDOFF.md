# Phase 2.9 handoff

Updated 2026-11-03 03:00 CET. Status: running. Read `PHASE_2_9_RESULTS.md` for the state of the work.

Resume everything after a stop, crash or power loss:

    bash scripts/v2/resume29.sh        # rebuilds remaining work from outputs on disk, starts one queue
    bash scripts/v2/pause29.sh         # stop on purpose; finished scenes and cells stay

Progress: `python scripts/v2/pending29.py $(grep -v '^#' jobs/p29_order.txt)`. Queue `.done` files list killed jobs, so never use them. Kill test on play job p29p_f1_004: SIGKILL mid-scene left 3 scenes and no temp files, pending check reports it unfinished.

Real restart test: the machine rebooted cleanly at 02:55 with every job running. On restart no partial file remained, finished scenes and cells were intact, and the two queues were rebuilt from disk with `resume29.sh 10 p29p` and `pending29.py`. In-flight scenes and cells are the only loss.

Layout: branch `nov_3_fixture_play_2_9`; results `results/oplay29/{play,om,wm,dev,final}`; job lists `jobs/p29_*.txt`; panels `docs/cross_effector_wm_2_9/PANELS.json`. Phase 2.8 evaluation source stays in `../om_locked_v2`, its results in `results/oplay28c`; neither is touched.
