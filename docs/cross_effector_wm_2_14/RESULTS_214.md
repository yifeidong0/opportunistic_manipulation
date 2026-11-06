# Phase 2.14 results — global frontier archive, cold-start transfer, matched play → world model → graph-MPC

Updated 2026-11-06 12:53 CET. **Status: PARTIAL — primary play panel running (updated 12:53).** Built by `scripts/v214/page214.py` from `results/phase_2_14/summary_*.json`, `mpc_summary.json`, `wm_err/ood.json` (commit c5eda9b, design sha 754e143554f9). Method: `METHOD_214.md`; decisions: `DECISIONS_214.md`; failures: `FAILURES_214.md`; handoff: `HANDOFF_214.md`.

## Verdict
_Written after every result of the phase is seen (pending)._

## What is being tested
1. **Gg, a global frontier archive**: every settled branch end of a session is stored as a full restorable simulator snapshot; the next decision starts from a prioritised historical snapshot instead of one of the current eight branch ends. Controls: **Ua** (same archive, uniform restore) isolates prioritisation from the restore privilege; **G0c** (Phase 2.13's kept local rule) and **U** (uniform play). Archive restoration is a simulator privilege: Gg / Ua results do not transfer to sequential real-robot execution; restores are counted and charged in a sensitivity analysis.
2. **Gt, cold-start transfer**: verified edges of the other contexts' G0c graphs compete (no guaranteed slot, 3-of-8 uniform floor) for the labelled set only during a frozen early window, ranked by a frozen advantage predictor; **Gts** shuffles the sources.
3. **Matched pipelines**: world models fine-tuned with identical recipes on U / G0c / Gg play; graph caches of the same arm replace the planner's own proposals; closed-loop MPC success measured in the simulator on a frozen manifest with balanced flat / tippable starts; cache-only and WM-only ablations.

Design: 18 primary contexts (6 tools × 6 objects × 3 fixtures, balanced sparse) + 9 OOD contexts (held-out tool category: scissors; held-out object instance: protein box; held-out category: toy bus), 12,000 charged ticks per context, 12 decisions per scene, K = 8 branches per decision, seeds 1–3 (development seeds 11–12 only for the pilot).

## Experiment 1 — global frontier archive (primary contrasts Gg − G0c and Gg − Ua)
![exploration](../../results/phase_2_14/figures/exploration.png)

### Exploration at equal charged ticks (18 primary contexts × seeds 1–3)
Curves at 5 / 10 / 20 / 50 / 100 % of the budget; AUC = mean of the curve; a session is truncated at the budget.

| arm | sessions (partial) | charged ticks | branches | distinct nodes (mean) | transitions (mean) | node-curve AUC | tool-induced settled face changes (sessions ≥ 1) | with fixture contact | flat → standing/edge | standing conversion | archive restores (in budget) | scenes wall-cut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| U · uniform play | 20 (1) | 240,000 | 4,048 | 19.35 | 15.7 | 10.71 | 206 (18/20) | 68 | 48 | 0.365 | 0 | 0/122 |
| G0c · local continuation rule (Phase 2.13 kept method) | 21 (2) | 252,000 | 4,103 | 20.67 | 16.19 | 11.124 | 279 (18/21) | 92 | 37 | 0.31 | 0 | 0/114 |
| Ua · random archive restore (control) | 21 (3) | 252,000 | 4,247 | 15.81 | 13.0 | 9.438 | 271 (15/21) | 66 | 43 | 0.389 | 687 | 0/66 |
| Gg · global frontier archive | 13 (1) | 156,000 | 2,739 | 20.77 | 18.0 | 11.169 | 377 (11/13) | 158 | 47 | 0.361 | 399 | 0/40 |

| contrast (paired by context × seed, cluster bootstrap, 95 %) | n | Δ distinct nodes | Δ transitions | Δ node AUC | Δ nodes @5 % | @10 % | @20 % | @50 % | Δ face changes | wins/ties/losses | Δ fixture-assisted | Δ flat→standing | Δ ticks to 80 % of U's nodes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Gg-G0c | 12 | -0.17 [-3.08, +2.58] (n = 12) | +1.50 [-2.42, +5.42] (n = 12) | -0.03 [-1.12, +1.13] (n = 12) | +0.17 [-0.83, +1.00] (n = 12) | +0.08 [-0.58, +0.75] (n = 12) | +0.25 [-1.08, +1.42] (n = 12) | -0.50 [-2.75, +1.58] (n = 12) | +16.92 [+2.58, +33.42] (n = 12) | 7/2/3 | +8.25 [-0.75, +20.83] (n = 12) | +2.08 [-0.00, +4.58] (n = 12) | +900.00 [-1000.00, +2700.00] (n = 12) |
| Gg-Ua | 13 | +3.92 [+2.00, +6.08] (n = 13) | +3.77 [+0.85, +7.00] (n = 13) | +1.22 [+0.39, +2.02] (n = 13) | +0.46 [-0.15, +1.15] (n = 13) | +0.08 [-0.85, +1.15] (n = 13) | +0.15 [-0.92, +1.15] (n = 13) | +1.46 [+0.38, +2.46] (n = 13) | +13.23 [+4.00, +25.62] (n = 13) | 9/2/2 | +9.00 [+0.39, +19.54] (n = 13) | +0.54 [-1.61, +3.08] (n = 13) | -92.31 [-1384.62, +1107.69] (n = 13) |
| G0c-U | 18 | +1.50 [-1.44, +4.28] (n = 18) | +0.67 [-2.00, +3.06] (n = 18) | +0.38 [-0.72, +1.49] (n = 18) | +0.22 [-0.17, +0.67] (n = 18) | +0.00 [-0.78, +0.78] (n = 18) | -0.17 [-1.06, +0.83] (n = 18) | +0.33 [-1.94, +2.39] (n = 18) | +3.44 [-0.67, +7.95] (n = 18) | 9/3/6 | +1.33 [-0.78, +3.94] (n = 18) | -0.78 [-2.56, +0.39] (n = 18) | -266.67 [-2200.00, +1666.67] (n = 18) |
| Ua-U | 20 | -3.35 [-6.25, -0.40] (n = 20) | -2.55 [-5.55, +0.60] (n = 20) | -1.15 [-2.07, -0.21] (n = 20) | +0.00 [-0.25, +0.30] (n = 20) | -0.20 [-0.95, +0.50] (n = 20) | -0.60 [-1.70, +0.45] (n = 20) | -1.60 [-3.40, +0.05] (n = 20) | +3.05 [-3.70, +10.75] (n = 20) | 7/3/10 | -0.10 [-2.25, +2.40] (n = 20) | -0.25 [-2.65, +2.20] (n = 20) | +180.00 [-1441.50, +1560.00] (n = 20) |
| Gg-U | 13 | +0.61 [-3.69, +5.15] (n = 13) | +1.69 [-3.54, +7.46] (n = 13) | +0.18 [-1.42, +1.81] (n = 13) | +0.46 [-0.23, +1.23] (n = 13) | +0.31 [-0.54, +1.15] (n = 13) | -0.15 [-1.39, +0.92] (n = 13) | -0.31 [-3.15, +2.38] (n = 13) | +20.92 [+4.23, +41.00] (n = 13) | 6/3/4 | +9.31 [-1.31, +23.00] (n = 13) | +0.46 [-1.61, +2.85] (n = 13) | +0.00 [-1846.15, +1846.15] (n = 13) |


### Archive diagnostics
![archive](../../results/phase_2_14/figures/archive.png)
![restore_cost](../../results/phase_2_14/figures/restore_cost.png)

| arm | archive entries (sum) | nodes | restores | expansions | repeated expansions | dead ends | new nodes found | yield (new nodes / expansion) | mean selection entropy | archive picks / local picks / no-pool |
|---|---|---|---|---|---|---|---|---|---|---|
| Ua | 2725 | 351 | 687 | 715 | 84 | 127 | 216 | 0.302 | 3.634 | 607 / 84 / 90 |
| Gg | 1963 | 295 | 399 | 440 | 43 | 40 | 208 | 0.473 | 2.125 | 375 / 78 / 27 |

**Restore-cost sensitivity** (each archive restore charged as equivalent simulator ticks, curves recomputed):

| contrast | Δ nodes, restores free | Δ nodes at 50 ticks per restore | at 200 ticks per restore | Δ node AUC at 50 | at 200 |
|---|---|---|---|---|---|
| Gg-G0c | -0.17 [-3.08, +2.58] (n = 12) | -1.33 [-4.08, +1.25] (n = 12) | -4.08 [-7.00, -1.08] (n = 12) | -0.68 [-1.65, +0.30] (n = 12) | -1.62 [-2.73, -0.47] (n = 12) |
| Gg-Ua | +3.92 [+2.00, +6.08] (n = 13) | +3.46 [+1.61, +5.54] (n = 13) | +2.54 [+0.39, +4.85] (n = 13) | +0.81 [+0.17, +1.43] (n = 13) | +0.61 [-0.09, +1.45] (n = 13) |
| Ua-U | -3.35 [-6.25, -0.40] (n = 20) | -4.15 [-6.95, -1.30] (n = 20) | -6.15 [-9.20, -3.55] (n = 20) | -1.42 [-2.33, -0.54] (n = 20) | -2.11 [-3.02, -1.28] (n = 20) |
| Gg-U | +0.61 [-3.69, +5.15] (n = 13) | -0.69 [-5.15, +3.92] (n = 13) | -3.62 [-8.46, +1.31] (n = 13) | -0.48 [-2.02, +1.05] (n = 13) | -1.42 [-3.08, +0.17] (n = 13) |


## Experiment 2 — cold-start transfer (Gt vs G0c vs Gts)
### Pilot (development seeds 11–12, 6 contexts; sources = G0c development graphs)
_Pilot not available yet._


### Confirmation panel (seeds 1–3, 18 primary contexts; sources = the other 17 contexts' G0c graphs of the same seed)
![coldstart](../../results/phase_2_14/figures/coldstart.png)

### Cold-start panel
_Not available yet._


### Transfer funnel
![funnel](../../results/phase_2_14/figures/funnel.png)

_Not available yet._


## Experiment 3 — matched play data → world model → graph cache → MPC
### World models (identical recipe: c5w warm start, 600 steps, equal charged-tick data budgets)
![wm_err](../../results/phase_2_14/figures/wm_err.png)

_Not available yet._


### Closed-loop MPC (simulator-measured success, frozen manifest of 308 trials in 22 contexts)
![mpc](../../results/phase_2_14/figures/mpc.png)

_Not available yet._


## Failures and limitations
See `FAILURES_214.md` (five contexts have no valid MPC goal layouts; archive restoration is not real-robot executable; CPU-only training).

## Reproduction
`HANDOFF_214.md` lists one resume command per stage; every session, trial and model is rebuilt from files on disk. Records: `results/phase_2_14/play/<arm>/s<seed>/<ctx>/` (index, graph, rec, trace, dlog, ticks, states, archive), `pilot/`, `transfer/`, `wm/`, `wm_err/`, `mpc/<ctrl>/<trial>.json`, `videos/`.
