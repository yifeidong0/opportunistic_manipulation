# Phase 2.13 handoff — transferable contact-transition graphs

Updated 2026-11-06 00:16 CET. **Status: play running** (10 guarded units `bdex-p213_<arm>_s<seed>`, seeds 1–2, five arms, 27 contexts each). Started 21:59:52 CET; hard deadline 2026-11-06 09:59 CET; render stop 09:44.

## Resume after a kill / power loss (everything is rebuilt from files on disk)

    cd ~/Documents/KTH/git/opportunistic_manipulation; source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman
    # pause
    for u in $(systemctl --user list-units 'bdex-p213*' --no-legend --plain | awk '{print $1}'); do systemctl --user stop "$u"; done
    # resume play (a context whose index.json says COMPLETE is skipped; a killed context resumes at its next scene)
    python scripts/v213/jobs213.py play --seeds 1 2 && scripts/guard/launch.sh q213_play 1G -- python scripts/guard/queue.py jobs/p213_play.txt --parallel 10 --global-prefix p213_ --min-free-gb 6
    # then analysis / probes / videos / page
    python scripts/v213/analyze213.py            # -> results/phase_2_13/summary.json
    python scripts/v213/page213.py               # -> docs/cross_effector_wm_2_13/RESULTS_213.md + artifacts/phase-2-13-contact-graphs/index.html

The code the jobs import is the snapshot `results/phase_2_13/snap/s1/` (src + scripts/v213), not the working tree.

## Where things are
Design (frozen 22:03, before any outcome): `results/phase_2_13/DESIGN_213.json` (copy here). Code: `src/opportunistic_play/graph213/` (binning, graph_store, telemetry), `scripts/v213/` (freeze213, play213, run_arm.sh, jobs213, smoke213). Tests: `src/opportunistic_play/tests/test_graph213.py` (11). Play records: `results/phase_2_13/play/<arm>/s<seed>/<ctx>/` (index.json, rec_*.json, trace_*.json, ticks_*.npz per-tick replay logs, states_*.npz saved decision states, graph.json, resource_log.csv). Smoke/gate-0 records: `results/phase_2_13/smoke/`.
