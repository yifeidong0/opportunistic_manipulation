# Phase 2.14 handoff

Updated 2026-11-06 11:42 CET. **Status: PRIMARY PLAY PANEL RUNNING (launched 11:56; U / G0c / Ua / Gg × seeds 1–3, queue `bdex-q214_panel`).** t0 11:34 CET, deadline 23:34 CET. Branch `nov_5_contact_graph_2_13` (Phase 2.14 work in `scripts/v214/`, `src/opportunistic_play/graph214/`, `results/phase_2_14/`, `docs/cross_effector_wm_2_14/`).

## Resume after a kill / power loss
Every stage is rebuilt from files on disk (index.json status COMPLETE per session; a finished unit is skipped). Commands are added here as each stage starts.

    # primary play panel (216 sessions; finished contexts are skipped)
    python scripts/v214/jobs214.py play --arms U G0c Ua Gg --seeds 1 2 3 --tag p --out jobs/p214_panel.txt && scripts/guard/launch.sh q214_panel 1G -- python scripts/guard/queue.py jobs/p214_panel.txt --parallel 11 --global-prefix p214_p --min-free-gb 8
    python scripts/v214/analyze214.py --root results/phase_2_14/play --arms U G0c Ua Gg --seeds 1 2 3 --out results/phase_2_14/summary_play.json

    cd ~/Documents/KTH/git/opportunistic_manipulation; source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman
    for u in $(systemctl --user list-units 'bdex-p214*' --no-legend --plain | awk '{print $1}'); do systemctl --user stop "$u"; done

## Where things are
Design `results/phase_2_14/DESIGN_214.json` (copy here). Plan `PLAN_214.md`, decisions `DECISIONS_214.md`, failures `FAILURES_214.md`, run log `RUN_LOG_214.md`, method `METHOD_214.md`, results `RESULTS_214.md` (generated).
