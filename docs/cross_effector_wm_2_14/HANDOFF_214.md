# Phase 2.14 handoff

Updated 2026-11-06 12:50 CET. **Status: Experiment 1 FINAL (Gg not kept; G0c − U replicates); Gt/Gts panel RUNNING (queue `bdex-q214_gt`); WM U / G0c done, Gg finishing (queue `bdex-q214_wm_gg`); MPC RUNNING: seed-0 primaries (`bdex-q214_mpc`) and ablations (`bdex-q214_mpc_abl`); second seed paused (relaunch: jobs_mpc214 mpc --seed 1 --suffix _s1); play arms Gn, Gh (user variant) and pilot-2 (Gv/Gvs/Gf/Gfs/Gt2/Gt2s/Gt on seeds 11–12) RUNNING; deadline extended to ~04:00 by the user (up to 10 more hours from 17:50).** t0 11:34 CET, deadline 23:59 CET (extended by the user at 16:33). Branch `nov_5_contact_graph_2_13` (Phase 2.14 work in `scripts/v214/`, `src/opportunistic_play/graph214/`, `results/phase_2_14/`, `docs/cross_effector_wm_2_14/`).

## Resume after a kill / power loss
Every stage is rebuilt from files on disk (index.json status COMPLETE per session; a finished unit is skipped). Commands are added here as each stage starts.

    # primary play panel (216 sessions; finished contexts are skipped)
    python scripts/v214/jobs214.py play --arms U G0c Ua Gg --seeds 1 2 3 --tag p --out jobs/p214_panel.txt && scripts/guard/launch.sh q214_panel 1G -- python scripts/guard/queue.py jobs/p214_panel.txt --parallel 11 --global-prefix p214_p --min-free-gb 8
    python scripts/v214/analyze214.py --root results/phase_2_14/play --arms U G0c Ua Gg --seeds 1 2 3 --out results/phase_2_14/summary_play.json
    # Gt pilot (development seeds 11-12; sources = results/phase_2_14/dev/G0c): scripts/v214/pilot214.sh ; keep rule: python scripts/v214/pilot_analyze214.py
    # then Gt / Gts panel (seeds 1-3, kept setting W / R): python scripts/v214/jobs214.py play --arms Gt Gts --seeds 1 2 3 --lib results/phase_2_14/play/G0c --tag g --extra "--window W --rank R" --out jobs/p214_gt.txt && scripts/guard/launch.sh q214_gt 1G -- python scripts/guard/queue.py jobs/p214_gt.txt --parallel 6 --global-prefix p214_g --min-free-gb 8
    # OOD U play (held-out WM evaluation set): python scripts/v214/jobs214.py play --arms U --seeds 1 --ctxs ood --tag o --out jobs/p214_ood.txt && scripts/guard/launch.sh q214_ood 1G -- python scripts/guard/queue.py jobs/p214_ood.txt --parallel 1 --global-prefix p214_o --min-free-gb 8
    # WMs: python scripts/v214/wmdata214.py && python scripts/v214/jobs_mpc214.py wm --arms U G0c Gg && scripts/guard/launch.sh q214_wm 1G -- python scripts/guard/queue.py jobs/p214_wm.txt --parallel 3 --global-prefix p214w --min-free-gb 8
    # MPC: python scripts/v214/jobs_mpc214.py mpc --ctrl M_U M_G0c M_Gg --subset all && scripts/guard/launch.sh q214_mpc 1G -- python scripts/guard/queue.py jobs/p214_mpc.txt --parallel 9 --global-prefix p214m --min-free-gb 8

    cd ~/Documents/KTH/git/opportunistic_manipulation; source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman
    for u in $(systemctl --user list-units 'bdex-p214*' --no-legend --plain | awk '{print $1}'); do systemctl --user stop "$u"; done

## Where things are
Design `results/phase_2_14/DESIGN_214.json` (copy here). Plan `PLAN_214.md`, decisions `DECISIONS_214.md`, failures `FAILURES_214.md`, run log `RUN_LOG_214.md`, method `METHOD_214.md`, results `RESULTS_214.md` (generated).
