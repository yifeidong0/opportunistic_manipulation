# Phase 2.13 handoff — transferable contact-transition graphs

Updated 2026-11-06 08:10 CET. **Status: phase CLOSED 02:29 (pre-registered result final); POST-HOC ITERATION COMPLETE 08:06 — kept play policy = G0c (continuation rule only): on untouched seeds 31–33 +1.68 nodes and +2.26 tool-induced face changes per session vs uniform play (81 pairs, intervals exclude 0); GS not kept; see ITERATION_213.md (results, verdict, resume commands) and DECISIONS 14–17.** Page https://claude.ai/artifact/5J7QZkaofaVn8X5FgbfDp9 (version 4, published 2026-11-06 08:55 CET: video links fixed, see FAILURES_213; private until shared). Started 2026-11-05 21:59:52 CET; closed 02:29 (deadline 09:59).

## Resume after a kill / power loss (everything is rebuilt from files on disk; a finished unit is skipped)

    cd ~/Documents/KTH/git/opportunistic_manipulation; source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman
    # stop everything
    for u in $(systemctl --user list-units 'bdex-p213*' --no-legend --plain | awk '{print $1}'); do systemctl --user stop "$u"; done
    # pre-registered play (snapshot s1): U S G0 G1 G1s × seeds 1 2 3  (complete; the command is a no-op)
    python scripts/v213/jobs213.py play --seeds 1 2 3 --snap s1 && scripts/guard/launch.sh q213_play 1G -- python scripts/guard/queue.py jobs/p213_play.txt --parallel 10 --global-prefix p213_ --min-free-gb 6
    # confirmation of the development variants (snapshot s2): U G2n G2 G0 × seeds 21 22
    python scripts/v213/jobs213.py play --seeds 21 22 --arms U G2n G2 G0 --root results/phase_2_13/conf --snap s2 --tag c && cp jobs/p213_play.txt jobs/p213_conf.txt && scripts/guard/launch.sh q213_conf 1G -- python scripts/guard/queue.py jobs/p213_conf.txt --parallel 8 --global-prefix p213_c --min-free-gb 8
    # oracle probes (anchor + first-step contexts, seed 1; complete)
    python scripts/v213/jobs213.py probe --seeds 1 --snap s1 && scripts/guard/launch.sh q213_probe 1G -- python scripts/guard/queue.py jobs/p213_probe.txt --parallel 4 --global-prefix p213p --min-free-gb 8
    # MPC trials (snapshot s2): face-change strata for M0 M1 M3 M2, all 135 for M0 M1
    python scripts/v213/jobs213.py mpc --snap s2 --ctrl M0 M1 && scripts/guard/launch.sh q213_mpc 1G -- python scripts/guard/queue.py jobs/p213_mpc.txt --parallel 6 --global-prefix p213m_ --min-free-gb 8
    python scripts/v213/jobs213.py mpc --snap s2 --subset _1 --ctrl M3 M2 && ...   # same queue pattern
    # world-model fine-tunes and error evaluation (snapshot s2; results/phase_2_13/wm/{U,G1}, wm_err/s3.json)
    python scripts/v213/wmdata213.py && python scripts/v213/jobs213.py wm --snap s2 && scripts/guard/launch.sh q213_wm 1G -- python scripts/guard/queue.py jobs/p213_wm.txt --parallel 3 --global-prefix p213w --min-free-gb 8
    # videos (one at a time), analysis, figures, page, QA, asset copies
    python scripts/v213/jobs213.py vid --snap s2 && scripts/guard/launch.sh q213_vid 1G -- python scripts/guard/queue.py jobs/p213_vid.txt --parallel 1 --global-prefix p213v --min-free-gb 8
    python scripts/v213/analyze213.py; python scripts/v213/analyze213.py --root results/phase_2_13/dev --arms U G2 G2n --seeds 11 12 --out results/phase_2_13/summary_dev.json
    python scripts/v213/analyze213.py --root results/phase_2_13/conf --arms U G0 G2n G2 --seeds 21 22 --out results/phase_2_13/summary_conf.json
    python scripts/v213/mpc_analyze213.py; PYTHONPATH=src python scripts/v213/figures213.py; python scripts/v213/page213.py "<status>"; OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json python scripts/v213/qa213.py; scripts/v213/assets213.sh

Snapshots: `results/phase_2_13/snap/s1` (pre-registered arms), `s2` (G2 / G2n, graph-MPC, WM jobs, renderer); both have an `assets` symlink to the repo assets.

## Where things are
Design `results/phase_2_13/DESIGN_213.json` (copy here, sha 4ee16605…). Code `src/opportunistic_play/graph213/` (binning, graph_store, telemetry, graph_mpc), `scripts/v213/` (freeze, play, run_arm.sh, jobs, smoke, probe, analyze, mpc_analyze, figures, video, page, qa, assets, wmdata, manifest, eval). Tests `src/opportunistic_play/tests/test_graph213.py` (11). Records: play `results/phase_2_13/play/<arm>/s<seed>/<ctx>/`, dev `…/dev/`, confirmation `…/conf/`, probes `…/probe/`, MPC `…/mpc/<ctrl>/<trial>.json`, WM `…/wm/`, `…/wm_err/`, videos `…/videos/` (copies in `interesting_results/213/`), summaries `summary.json`, `summary_dev.json`, `summary_conf.json`, `mpc_summary.json`, figures `figures/`. Page `artifacts/phase-2-13-contact-graphs/index.html` (offline).
