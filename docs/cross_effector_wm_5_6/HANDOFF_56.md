# Phase 5.6 handoff

Updated: 2026-11-27 04:02 CET. Read PLAN_56.md (specification), then DECISIONS_56.md, RUN_LOG_56.md, METHOD_56.md, RESULTS_56.md (generated: `python3 scripts/v56/res56.py`). Nothing is committed (user rule). Phase started 2026-11-26 23:58:58 CET; minimum run until 09:00 CET.

## After a restart or power loss (one command, tested 00:08)

1. `bash scripts/guard/launch.sh p56_crashcheck 3G --env opman --wait -- python scripts/v55b/crashcheck55b.py --apply --since "YYYY-MM-DD HH:MM" $(ls -d results/phase_5_6/eval/*/*/* results/phase_5_6/data/*/*/* 2>/dev/null)` (set --since ~30 min before the crash)
2. `bash scripts/v56/resume56.sh` — restarts every unfinished driver (D1 / D2 training, screen batches A and B, and later stages listed in scripts/v56/stages56.sh); drivers are stateless and workers skip finished trials / models.

## State (04:02)

- **Recipe (Ours 5.6 = L_all_stop)**: frozen C_all model (results/phase_5_5b/models/ctl/C_all) + scripts/v56/mpc56x.py `--arm wm --pool full --max-decisions 48 --tick-scale 2 --kin-check --refine-multi --wm-sel hinge --pool-mult 2 --stop-rot 12 --stop-pos 2.4`. The original budget (`--max-decisions 24`, no `--tick-scale`) gives the same Dev55 result (58/72) with fewer decisions.
- **Fresh suites (each arm run once)**: Conf56 C_all 36 / Ours 5.6 seeds 0, 1, 2 = 51, 54, 56 of 72; Conf56b C_all 33 / 60, 59, 56. Pooled seed 0: 111/144 vs 69/144 (+29.2 pp, [+18.8, +40.3]; losses 10 vs 11).
- **Dev55**: Ours 5.6 58/72 (C_all 37); privileged with the same settings 71/72; transfer of the controller to B-combined 34 → 55 and PC_face_flip 36 → 56; ablations −9 pool, −8 refinement candidates, −6 hinge, −3 reachability; attribution: 86 % of high-regret decisions are within-face pose errors.
- **Running**: R_stop (max member loss probability, G17) and O_Lall_stop (privileged reference, G18) on Conf56 and Conf56b; tails of exploratory screens.
- **Deliverables written**: REPORT_56.md (draft, sections 0–6), RESULTS_56.md (generated), figures (results/phase_5_6/figures: fresh, transfer, dev55, panel, screen56, budget), videos (results/phase_5_6/videos/same_repose.mp4, same_reorient.mp4), interesting_results/56 (copies + README).
- **Next**: fold R_stop / O_Lall_stop fresh results into REPORT §0–1; finalize §7–9; morning summary by 09:00. Further claims need a new fresh suite (Conf56 and Conf56b are both used).
