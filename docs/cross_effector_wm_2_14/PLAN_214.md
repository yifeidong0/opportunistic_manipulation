# Phase 2.14 plan — global frontier archive, cold-start transfer, matched play → world model → graph-MPC

Written 2026-11-06 11:42 CET (t0 = 11:34 CET, deadline 23:34 CET). Instructions: `PHASE_2_14_CLAUDE_EXECUTION_12H.md` (+ `PHASE_2_14_PLAN_CN.md`); design frozen in `DESIGN_214.json` (sha in the file). Standing rules: `CLAUDE.md`.

## Hypotheses (falsifiable, primary contrasts fixed before any run)
- **H1 (global restoration):** Gg − G0c > 0 on distinct nodes and on tool-induced settled face changes at equal charged ticks (54 pairs: 18 primary contexts × seeds 1–3).
- **H2 (intelligent frontier vs restore privilege):** Gg − Ua > 0 on the same metrics. Both H1 and H2 must hold to claim that global frontier prioritisation helps.
- **H3 (cold-start transfer):** Gt − G0c > 0 and Gt − Gts > 0 on node / transition AUC at 5 / 10 / 20 % of the budget and on ticks-to-reference coverage, with no loss on final metrics.
- **H4 (matched world model):** WM fine-tuned on G0c or Gg play has lower mode-balanced free-running error than the U-tuned WM on untouched OOD-context rollouts.
- **H5 (cache / pipeline):** under the same WM, the matching graph cache raises simulator-measured MPC success (paired discordant counts); the full matched pipelines M_G0c / M_Gg beat M_U.
- **Reachability limit (reported, not a hypothesis):** flat-start support-face goals remain near zero for every controller unless the play data contain flat-to-standing edges.

## Schedule (absolute, CET)
| window | work | gate |
|---|---|---|
| 11:34–12:14 | prior records, hardware, assets, throughput priors, DESIGN_214.json | design frozen before any primary run |
| 12:14–13:34 | graph214 archive + play214 (U, G0c, Ua, Gg, Gt, Gts), smoke: deterministic restore (20 entries), equal tick accounting, no RAM growth, resume | all three checks pass |
| 13:34–15:50 | primary play panel U / G0c / Ua / Gg × 18 contexts × seeds 1–3 (216 sessions, 11 units); G0c dev runs + Gt pilot on seeds 11–12 | keep rule of DESIGN transfer.pilot |
| 15:50–18:05 | Gt / Gts panel on seeds 1–3; OOD U play (seed 1); WM fine-tunes U / G0c / Gg (equal budgets); MPC manifest | checkpoints + learning curves |
| 18:05–22:10 | paired MPC: M_U, M_G0c, M_Gg on 378 trials; then cache / WM ablations on the face + repose strata | stop adding variants at 21:30 |
| 22:10–23:34 | statistics, figures, two same-scene videos, QA, RESULTS / HANDOFF, artifact | render stop 22:40 |

## Priority under time pressure
1. U / G0c / Ua / Gg exploration with full accounting; 2. Gt / G0c / Gts cold start; 3. M_U / M_G0c / M_Gg; 4. G0 pipeline and secondary ablations; 5. extra videos.
