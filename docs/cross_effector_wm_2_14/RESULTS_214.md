# Phase 2.14 results — global frontier archive, cold-start transfer, matched play → world model → graph-MPC

Updated 2026-11-07 06:58 CET. **Status: COMPLETE (qualitative videos added 06:58).** Built by `scripts/v214/page214.py` from `results/phase_2_14/summary_*.json`, `mpc_summary.json`, `wm_err/ood.json` (commit 2d3efbd, design sha 754e143554f9). Method: `METHOD_214.md`; decisions: `DECISIONS_214.md`; failures: `FAILURES_214.md`; handoff: `HANDOFF_214.md`.

## Verdict
**Verdict (written after every result was seen).** **Exploration (H1/H2):** restoring prioritised historical simulator states (Gg) does not beat the local continuation rule G0c: coverage −1.9 nodes [−4.1, +0.4] and face changes +4.5 [−0.9, +10.8] over 54 pairs; prioritisation beats random restoration (+4.1 nodes [+2.5, +5.7], +9.6 face changes [+5.4, +14.4]), and random restoration itself costs coverage (Ua − U −3.9 [−5.8, −1.9]); the novelty-only control Gn shows the loss comes from restoration, not from the tipping / fixture terms. The user's variant Gh (chain locally while a step finds a new node, else jump to the best never-expanded state) removes the loss (nodes −0.04 [−1.9, +1.8] vs G0c) and keeps the rare-event gain (+7.1 face changes [+2.9, +12.0]) with 30 % fewer restores, but does not raise coverage above G0c. Archive restoration is a simulator privilege. **Action transfer (H3):** cold-start transfer of verified source actions (Gt) gives no early or final advantage (node AUC +0.03 [−0.63, +0.78]; first flat-to-standing later by 1,056 ticks [+72, +2,116]); shuffled sources cost coverage; same-object sources and family priors are worse than the local rule. **Statistics transfer (user direction):** replacing the hand-written tipping / fixture terms of the continuation rule by P(useful | gravity cell, gap bin, tipping-ease bin) estimated from other contexts' graphs (Gv) is the first positive transfer result of this series: on untouched seeds 21–23, +1.56 distinct nodes [+0.26, +2.89] and +4.9 tool-induced face changes [+1.8, +8.1] over G0c (54 pairs), +2.6 nodes over its shuffled control, which is itself below G0c. It does not hold on unseen categories (27 pairs: −0.8 nodes [−2.9, +1.3]), so the claim is bounded to the tool and object set the statistic was estimated on; the local rule G0c holds out of category (+3.8 nodes [+1.4, +6.3] vs U, third and fourth replications of Phase 2.13). **World models (H4):** identically trained fine-tunes on U / G0c / Gg play differ by ≤ 1 % in held-out error (0.996 / 0.990 / 0.999; no fine-tune 1.028; 499 rollouts from unseen contexts). Not supported. **Pipelines and caches (H5):** on 308 frozen trials × 2 planner seeds (≈ 550 valid pairs) M_U 50.1 %, M_G0c 50.1 %, M_Gg 50.7 %, every contrast within ±1 pp with ±3.5 pp intervals; cache-only, WM-only, shuffled-cache and no-fine-tune ablations on the 176 hard trials are all within ±5 pp with ±7–9 pp intervals. Not supported, with narrow intervals. **Old benchmark (user target 80 %):** the best known controller r1_m3h, completed on the full Phase 2.10b official matrix, scores 621/957 = 64.9 % (+5.6 pp [+2.9, +7.9] over the frozen controller on 935 paired trials, discordant 102 / 50); face-change strata stay at 9–31 % for every controller, and a side-contact proposal filter on those strata was null (−0.7 pp [−6.3, +4.8], stopped for futility). 80 % is not reachable with the current primitive set: about 90 % of generated contacts press the top face and the remaining side contacts do not tip the objects. **Reachability limit:** every result of the phase points to the same bottleneck as Phases 2.12–2.13: flat objects do not tip under pushes; the next lever is a lifting or wall-braced edge-lift primitive, which is generator and physics work. **Operational:** 1,081 play sessions, 4,196 MPC trials, 3 world models, 13 videos; 0 of ≈ 2,300 scenes wall-cut; slice peak 15 GB of 19, no OOM; two self-inflicted stalls (edit error, queue starvation) recorded in FAILURES with no lost data.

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
| U · uniform play | 54 (0) | 648,000 | 12,189 | 22.98 | 18.74 | 11.937 | 540 (49/54) | 209 | 156 | 0.22 | 0 | 0/371 |
| G0c · local continuation rule (Phase 2.13 kept method) | 54 (0) | 648,000 | 11,463 | 25.15 | 21.39 | 12.333 | 837 (45/54) | 462 | 87 | 0.211 | 0 | 0/286 |
| Ua · random archive restore (control) | 54 (0) | 648,000 | 12,079 | 19.13 | 15.11 | 10.378 | 564 (45/54) | 202 | 65 | 0.213 | 1957 | 0/186 |
| Gg · global frontier archive | 54 (0) | 648,000 | 11,795 | 23.22 | 19.85 | 11.781 | 1082 (43/54) | 546 | 114 | 0.23 | 1677 | 0/172 |
| Gn · novelty-only archive (control) | 54 (0) | 648,000 | 11,993 | 23.67 | 19.96 | 11.922 | 852 (41/54) | 445 | 96 | 0.215 | 1717 | 0/176 |
| Gh · local chain + jump to the best fresh archived state (user variant, post hoc) | 54 (0) | 648,000 | 11,778 | 25.11 | 22.2 | 12.511 | 1223 (44/54) | 606 | 87 | 0.256 | 1167 | 0/181 |

| contrast (paired by context × seed, cluster bootstrap, 95 %) | n | Δ distinct nodes | Δ transitions | Δ node AUC | Δ nodes @5 % | @10 % | @20 % | @50 % | Δ face changes | wins/ties/losses | Δ fixture-assisted | Δ flat→standing | Δ ticks to 80 % of U's nodes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Gg-G0c | 54 | -1.93 [-4.09, +0.43] (n = 54) | -1.54 [-4.41, +1.46] (n = 54) | -0.55 [-1.36, +0.40] (n = 54) | +0.04 [-0.28, +0.37] (n = 54) | -0.17 [-0.63, +0.37] (n = 54) | -0.26 [-1.17, +0.76] (n = 54) | -0.44 [-2.07, +1.30] (n = 54) | +4.54 [-0.85, +10.81] (n = 54) | 22/6/26 | +1.56 [-2.24, +6.04] (n = 54) | +0.50 [-0.63, +1.70] (n = 54) | +100.00 [-922.22, +1055.56] (n = 54) |
| Gg-Ua | 54 | +4.09 [+2.54, +5.68] (n = 54) | +4.74 [+2.72, +6.89] (n = 54) | +1.40 [+0.69, +2.19] (n = 54) | +0.20 [-0.13, +0.54] (n = 54) | +0.18 [-0.46, +0.89] (n = 54) | +0.63 [-0.17, +1.52] (n = 54) | +1.91 [+0.65, +3.28] (n = 54) | +9.59 [+5.37, +14.43] (n = 54) | 30/9/15 | +6.37 [+2.96, +10.44] (n = 54) | +0.91 [+0.00, +1.94] (n = 54) | -344.44 [-1033.33, +322.22] (n = 54) |
| G0c-U | 54 | +2.17 [+0.52, +3.85] (n = 54) | +2.65 [+0.63, +4.82] (n = 54) | +0.40 [-0.38, +1.13] (n = 54) | +0.13 [-0.11, +0.39] (n = 54) | +0.15 [-0.35, +0.69] (n = 54) | -0.32 [-1.37, +0.70] (n = 54) | -0.15 [-1.85, +1.48] (n = 54) | +5.50 [+2.39, +8.74] (n = 54) | 29/7/18 | +4.68 [+2.06, +7.50] (n = 54) | -1.28 [-2.30, -0.33] (n = 54) | -155.56 [-1133.33, +822.22] (n = 54) |
| Ua-U | 54 | -3.85 [-5.80, -1.94] (n = 54) | -3.63 [-5.67, -1.69] (n = 54) | -1.56 [-2.35, -0.77] (n = 54) | -0.04 [-0.22, +0.13] (n = 54) | -0.20 [-0.69, +0.24] (n = 54) | -1.20 [-2.17, -0.26] (n = 54) | -2.50 [-4.28, -0.80] (n = 54) | +0.44 [-2.72, +3.87] (n = 54) | 14/11/29 | -0.13 [-1.96, +1.78] (n = 54) | -1.69 [-3.20, -0.26] (n = 54) | +288.89 [-644.44, +1222.22] (n = 54) |
| Gg-U | 54 | +0.24 [-2.19, +2.87] (n = 54) | +1.11 [-1.76, +4.06] (n = 54) | -0.16 [-1.20, +0.95] (n = 54) | +0.17 [-0.13, +0.50] (n = 54) | -0.02 [-0.63, +0.59] (n = 54) | -0.57 [-1.70, +0.59] (n = 54) | -0.59 [-2.56, +1.33] (n = 54) | +10.04 [+4.24, +16.83] (n = 54) | 26/8/20 | +6.24 [+2.31, +10.98] (n = 54) | -0.78 [-2.33, +0.69] (n = 54) | -55.56 [-866.67, +777.78] (n = 54) |
| Gn-Gg | 54 | +0.44 [-1.13, +2.00] (n = 54) | +0.11 [-1.81, +2.08] (n = 54) | +0.14 [-0.41, +0.67] (n = 54) | -0.11 [-0.35, +0.11] (n = 54) | -0.04 [-0.41, +0.28] (n = 54) | -0.18 [-0.87, +0.41] (n = 54) | +0.59 [-0.41, +1.57] (n = 54) | -4.26 [-7.68, -1.11] (n = 54) | 11/13/30 | -1.87 [-5.52, +1.22] (n = 54) | -0.33 [-1.26, +0.54] (n = 54) | -633.33 [-1333.33, +11.39] (n = 54) |
| Gn-Ua | 54 | +4.54 [+3.06, +6.15] (n = 54) | +4.85 [+2.81, +7.09] (n = 54) | +1.54 [+0.94, +2.17] (n = 54) | +0.09 [-0.22, +0.41] (n = 54) | +0.15 [-0.41, +0.72] (n = 54) | +0.44 [-0.20, +1.09] (n = 54) | +2.50 [+1.26, +3.76] (n = 54) | +5.33 [+2.33, +8.56] (n = 54) | 29/11/14 | +4.50 [+1.65, +7.78] (n = 54) | +0.57 [-0.46, +1.61] (n = 54) | -977.78 [-1777.78, -266.67] (n = 54) |
| Gn-G0c | 54 | -1.48 [-3.31, +0.41] (n = 54) | -1.43 [-4.15, +1.22] (n = 54) | -0.41 [-1.10, +0.36] (n = 54) | -0.07 [-0.41, +0.26] (n = 54) | -0.20 [-0.63, +0.20] (n = 54) | -0.44 [-1.26, +0.33] (n = 54) | +0.15 [-1.33, +1.72] (n = 54) | +0.28 [-3.43, +4.24] (n = 54) | 18/10/26 | -0.32 [-3.17, +2.96] (n = 54) | +0.17 [-0.80, +1.19] (n = 54) | -533.33 [-1555.56, +422.22] (n = 54) |
| Gn-U | 54 | +0.69 [-1.52, +2.94] (n = 54) | +1.22 [-1.54, +3.94] (n = 54) | -0.01 [-0.96, +0.93] (n = 54) | +0.06 [-0.26, +0.39] (n = 54) | -0.06 [-0.63, +0.50] (n = 54) | -0.76 [-1.76, +0.18] (n = 54) | +0.00 [-1.93, +1.89] (n = 54) | +5.78 [+1.54, +10.46] (n = 54) | 24/11/19 | +4.37 [+1.28, +7.65] (n = 54) | -1.11 [-2.67, +0.20] (n = 54) | -688.89 [-1622.78, +245.00] (n = 54) |
| Gh-G0c | 54 | -0.04 [-1.85, +1.81] (n = 54) | +0.81 [-1.39, +3.26] (n = 54) | +0.18 [-0.55, +0.90] (n = 54) | -0.18 [-0.44, +0.04] (n = 54) | -0.15 [-0.63, +0.30] (n = 54) | +0.15 [-0.72, +0.98] (n = 54) | +1.11 [-0.33, +2.67] (n = 54) | +7.15 [+2.94, +11.96] (n = 54) | 27/8/19 | +2.67 [+0.15, +5.43] (n = 54) | +0.00 [-0.74, +0.69] (n = 54) | -1133.33 [-2022.22, -266.67] (n = 54) |
| Gh-Gg | 54 | +1.89 [-0.06, +3.83] (n = 54) | +2.35 [-0.37, +4.96] (n = 54) | +0.73 [-0.09, +1.51] (n = 54) | -0.22 [-0.52, +0.06] (n = 54) | +0.02 [-0.54, +0.56] (n = 54) | +0.41 [-0.46, +1.31] (n = 54) | +1.56 [+0.06, +3.11] (n = 54) | +2.61 [-2.44, +7.56] (n = 54) | 25/10/19 | +1.11 [-2.69, +4.50] (n = 54) | -0.50 [-1.46, +0.35] (n = 54) | -1233.33 [-2066.67, -421.94] (n = 54) |
| Gh-Gn | 54 | +1.44 [-0.33, +3.28] (n = 54) | +2.24 [-0.37, +4.96] (n = 54) | +0.59 [-0.20, +1.41] (n = 54) | -0.11 [-0.44, +0.20] (n = 54) | +0.06 [-0.44, +0.59] (n = 54) | +0.59 [-0.28, +1.50] (n = 54) | +0.96 [-0.59, +2.54] (n = 54) | +6.87 [+2.87, +11.17] (n = 54) | 32/12/10 | +2.98 [-0.43, +6.48] (n = 54) | -0.17 [-1.15, +0.70] (n = 54) | -600.00 [-1556.11, +333.33] (n = 54) |
| Gh-U | 54 | +2.13 [-0.07, +4.33] (n = 54) | +3.46 [+0.81, +6.28] (n = 54) | +0.57 [-0.41, +1.53] (n = 54) | -0.06 [-0.33, +0.22] (n = 54) | +0.00 [-0.52, +0.56] (n = 54) | -0.17 [-1.39, +1.02] (n = 54) | +0.96 [-0.98, +2.78] (n = 54) | +12.65 [+7.41, +18.44] (n = 54) | 31/8/15 | +7.35 [+3.98, +11.11] (n = 54) | -1.28 [-2.78, +0.06] (n = 54) | -1288.89 [-2244.44, -355.56] (n = 54) |


### Archive diagnostics
![archive](../../results/phase_2_14/figures/archive.png)
![restore_cost](../../results/phase_2_14/figures/restore_cost.png)

| arm | archive entries (sum) | nodes | restores | expansions | repeated expansions | dead ends | new nodes found | yield (new nodes / expansion) | mean selection entropy | archive picks / local picks / no-pool |
|---|---|---|---|---|---|---|---|---|---|---|
| Ua | 7633 | 1099 | 1957 | 2013 | 273 | 343 | 674 | 0.335 | 3.718 | 1707 / 214 / 278 |
| Gg | 8529 | 1361 | 1677 | 1859 | 176 | 184 | 967 | 0.52 | 2.194 | 1541 / 333 / 157 |
| Gn | 8757 | 1350 | 1717 | 1903 | 173 | 229 | 952 | 0.5 | 2.29 | 1553 / 330 / 196 |
| Gh | 9286 | 1453 | 1167 | 1958 | 0 | 241 | 1054 | 0.538 | 3.973 | 1002 / 922 / 215 |

**Restore-cost sensitivity** (each archive restore charged as equivalent simulator ticks, curves recomputed):

| contrast | Δ nodes, restores free | Δ nodes at 50 ticks per restore | at 200 ticks per restore | Δ node AUC at 50 | at 200 |
|---|---|---|---|---|---|
| Gg-G0c | -1.93 [-4.09, +0.43] (n = 54) | -3.26 [-5.43, -0.94] (n = 54) | -6.11 [-8.37, -3.74] (n = 54) | -1.14 [-1.93, -0.23] (n = 54) | -2.13 [-2.94, -1.24] (n = 54) |
| Gg-Ua | +4.09 [+2.54, +5.68] (n = 54) | +3.94 [+2.43, +5.54] (n = 54) | +3.39 [+1.94, +4.93] (n = 54) | +1.29 [+0.62, +2.04] (n = 54) | +1.18 [+0.55, +1.87] (n = 54) |
| Ua-U | -3.85 [-5.80, -1.94] (n = 54) | -5.04 [-6.96, -3.15] (n = 54) | -7.33 [-9.43, -5.39] (n = 54) | -2.04 [-2.82, -1.27] (n = 54) | -2.92 [-3.69, -2.14] (n = 54) |
| Gg-U | +0.24 [-2.19, +2.87] (n = 54) | -1.09 [-3.48, +1.46] (n = 54) | -3.94 [-6.41, -1.39] (n = 54) | -0.75 [-1.76, +0.30] (n = 54) | -1.74 [-2.73, -0.72] (n = 54) |
| Gn-Gg | +0.44 [-1.13, +2.00] (n = 54) | +0.96 [-0.50, +2.41] (n = 54) | +0.63 [-0.72, +1.94] (n = 54) | +0.38 [-0.12, +0.86] (n = 54) | +0.18 [-0.25, +0.59] (n = 54) |
| Gn-G0c | -1.48 [-3.31, +0.41] (n = 54) | -2.30 [-4.17, -0.33] (n = 54) | -5.48 [-7.48, -3.43] (n = 54) | -0.76 [-1.47, +0.00] (n = 54) | -1.96 [-2.66, -1.19] (n = 54) |
| Gh-G0c | -0.04 [-1.85, +1.81] (n = 54) | -0.81 [-2.70, +1.13] (n = 54) | -2.72 [-4.85, -0.67] (n = 54) | -0.12 [-0.88, +0.64] (n = 54) | -0.85 [-1.64, -0.07] (n = 54) |
| Gh-Gg | +1.89 [-0.06, +3.83] (n = 54) | +2.44 [+0.56, +4.37] (n = 54) | +3.39 [+1.54, +5.30] (n = 54) | +1.03 [+0.22, +1.82] (n = 54) | +1.28 [+0.47, +2.11] (n = 54) |


## Experiment 2 — cold-start transfer (Gt vs G0c vs Gts)
### Pilot (development seeds 11–12, 6 contexts; sources = G0c development graphs)
| setting (window, ranking) | n pairs | Δ node AUC @20 % (keep rule) | Δ nodes @5 % | @10 % | @20 % | Δ final nodes | Δ face changes | funnel retrieved → executed → new node |
|---|---|---|---|---|---|---|---|---|
| w1200_predictor | 12 | -0.86 | -0.75 | -0.58 | -1.25 | -1.92 | -4.67 | 456 → 87 → 44 |
| w1200_descriptor | 12 | -1.00 | -0.17 | -0.67 | -1.83 | -1.17 | -1.50 | 480 → 15 → 10 |
| w2400_predictor | 12 | -1.05 | -0.75 | -0.58 | -1.92 | -1.67 | -1.08 | 864 → 149 → 76 |
| w2400_descriptor | 12 | -1.21 | -0.17 | -0.67 | -2.42 | -3.50 | -4.42 | 864 → 27 → 17 |

**Kept setting: `w1200_predictor`** (rule declared in DESIGN transfer.pilot; development seeds 11–12 only).


### Confirmation panel (seeds 1–3, 18 primary contexts; sources = the other 17 contexts' G0c graphs of the same seed)
![coldstart](../../results/phase_2_14/figures/coldstart.png)

### Cold-start panel
Primary metrics are the early curves (5 / 10 / 20 %) and ticks to reference coverage; final metrics expose negative transfer.

| arm | sessions (partial) | charged ticks | branches | distinct nodes (mean) | transitions (mean) | node-curve AUC | tool-induced settled face changes (sessions ≥ 1) | with fixture contact | flat → standing/edge | standing conversion | archive restores (in budget) | scenes wall-cut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G0c · local continuation rule (Phase 2.13 kept method) | 54 (0) | 648,000 | 11,463 | 25.15 | 21.39 | 12.333 | 837 (45/54) | 462 | 87 | 0.211 | 0 | 0/286 |
| Gt · cold-start transfer | 54 (0) | 648,000 | 11,574 | 24.74 | 20.17 | 12.367 | 814 (47/54) | 438 | 77 | 0.241 | 0 | 0/271 |
| Gts · shuffled transfer (control) | 54 (0) | 648,000 | 11,425 | 23.59 | 19.33 | 12.167 | 729 (43/54) | 376 | 63 | 0.22 | 0 | 0/296 |

| contrast (paired by context × seed, cluster bootstrap, 95 %) | n | Δ distinct nodes | Δ transitions | Δ node AUC | Δ nodes @5 % | @10 % | @20 % | @50 % | Δ face changes | wins/ties/losses | Δ fixture-assisted | Δ flat→standing | Δ ticks to 80 % of U's nodes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Gt-G0c | 54 | -0.41 [-1.87, +1.19] (n = 54) | -1.22 [-3.17, +0.85] (n = 54) | +0.03 [-0.63, +0.78] (n = 54) | +0.02 [-0.43, +0.44] (n = 54) | -0.09 [-0.78, +0.57] (n = 54) | +0.41 [-0.50, +1.31] (n = 54) | +0.24 [-1.11, +1.72] (n = 54) | -0.43 [-3.09, +2.35] (n = 54) | 23/15/16 | -0.44 [-2.52, +1.74] (n = 54) | -0.18 [-1.02, +0.52] (n = 54) | -477.78 [-1411.11, +444.44] (n = 54) |
| Gt-Gts | 54 | +1.15 [-0.26, +2.65] (n = 54) | +0.83 [-0.70, +2.57] (n = 54) | +0.20 [-0.52, +1.00] (n = 54) | +0.06 [-0.37, +0.48] (n = 54) | -0.18 [-0.80, +0.46] (n = 54) | +0.28 [-0.70, +1.26] (n = 54) | -0.30 [-1.76, +1.26] (n = 54) | +1.57 [-1.48, +4.50] (n = 54) | 26/11/17 | +1.15 [-1.17, +3.43] (n = 54) | +0.26 [-0.44, +1.02] (n = 54) | +411.11 [-544.44, +1266.67] (n = 54) |
| Gts-G0c | 54 | -1.56 [-2.83, -0.32] (n = 54) | -2.06 [-3.76, -0.35] (n = 54) | -0.17 [-0.90, +0.56] (n = 54) | -0.04 [-0.61, +0.52] (n = 54) | +0.09 [-0.74, +0.93] (n = 54) | +0.13 [-0.89, +1.13] (n = 54) | +0.54 [-0.83, +1.93] (n = 54) | -2.00 [-5.04, +1.22] (n = 54) | 12/14/28 | -1.59 [-3.85, +0.89] (n = 54) | -0.44 [-1.35, +0.37] (n = 54) | -888.89 [-1977.78, +133.33] (n = 54) |


### Transfer funnel
![funnel](../../results/phase_2_14/figures/funnel.png)

| arm | retrieved | instantiated | ik | selected | displaced | executed | same_mode | new_node | flat_to_standing | face_change | window_decisions |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Gt | 2220 | 1791 | 610 | 361 | 360 | 454 | 140 | 247 | 3 | 19 | 185 |
| Gts | 2304 | 1731 | 605 | 395 | 394 | 494 | 118 | 291 | 2 | 22 | 192 |


## Experiment 2b — transfer of statistics instead of actions (second study, user direction; DECISIONS 12–15)
Three directions, each with a shuffled control: **Gv** replaces the hand-written tipping / fixture terms of the continuation rule by P_src(useful | state class) estimated from the other contexts' graphs; **Gf** orders the proposal pool by P_src(useful | state class, proposal family); **Gt2** restricts cold-start sources to same-object contexts. Pilot on development seeds, then the kept arm on untouched seeds 21–23 against freshly run G0c and U.

### Pilot-2 (development seeds 11–12)
| arm (vs G0c, development seeds 11–12, 6 contexts) | n pairs | Δ distinct nodes | Δ node AUC @20 % | Δ transitions | Δ face changes | funnel retrieved → IK → selected → executed → new node → face change |
|---|---|---|---|---|---|---|
| Gv · state-value transfer in the continuation rule | 12 | +0.50 [-2.92, +3.92] (n = 12) | +0.24 [-0.29, +0.86] (n = 12) | -0.42 [-2.75, +1.92] (n = 12) | +2.75 [-2.50, +8.67] (n = 12) | 0 → 0 → 0 → 0 → 0 → 0 |
| Gvs · Gv with shuffled classes (control) | 12 | -0.92 [-5.67, +3.50] (n = 12) | -0.33 [-0.94, +0.28] (n = 12) | -1.67 [-5.92, +2.08] (n = 12) | -2.83 [-9.33, +2.67] (n = 12) | 0 → 0 → 0 → 0 → 0 → 0 |
| Gf · family-prior transfer in the pool | 12 | -1.58 [-6.08, +2.42] (n = 12) | -1.41 [-2.47, -0.40] (n = 12) | -0.08 [-6.33, +5.25] (n = 12) | -0.25 [-9.67, +8.50] (n = 12) | 0 → 0 → 0 → 0 → 0 → 0 |
| Gfs · shuffled (control) | 12 | -0.67 [-5.33, +3.83] (n = 12) | -0.86 [-1.92, +0.06] (n = 12) | +0.83 [-5.17, +6.83] (n = 12) | +1.67 [-8.42, +11.92] (n = 12) | 0 → 0 → 0 → 0 → 0 → 0 |
| Gt2 · cold start, same-object sources | 12 | -2.75 [-6.67, +0.83] (n = 12) | -1.12 [-2.48, +0.14] (n = 12) | -3.08 [-7.58, +0.92] (n = 12) | -2.08 [-9.58, +4.75] (n = 12) | 492 → 121 → 70 → 85 → 44 → 8 |
| Gt2s · shuffled (control) | 12 | -0.08 [-4.00, +4.33] (n = 12) | -0.25 [-1.98, +1.33] (n = 12) | +0.83 [-3.75, +6.17] (n = 12) | -1.92 [-8.25, +4.83] (n = 12) | 458 → 127 → 97 → 97 → 58 → 8 |
| Gt · cold-start transfer | 12 | -2.50 [-5.33, +0.17] (n = 12) | -0.24 [-1.67, +1.07] (n = 12) | -0.75 [-5.08, +5.00] (n = 12) | +1.00 [-6.67, +9.67] (n = 12) | 504 → 118 → 61 → 81 → 43 → 3 |

**Kept by the rules of DECISIONS 12:** Gv; not kept: Gf, Gt2.


### Confirmation (untouched seeds 21–23, 18 primary contexts)
![conf2](../../results/phase_2_14/figures/conf2.png)

### Confirmation of the kept statistics-transfer arm
Seeds never used for any decision; G0c and U re-run on the same seeds under identical conditions.

| arm | sessions (partial) | charged ticks | branches | distinct nodes (mean) | transitions (mean) | node-curve AUC | tool-induced settled face changes (sessions ≥ 1) | with fixture contact | flat → standing/edge | standing conversion | archive restores (in budget) | scenes wall-cut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| U · uniform play | 54 (0) | 648,000 | 12,136 | 20.96 | 16.54 | 11.089 | 447 (43/54) | 171 | 83 | 0.207 | 0 | 0/381 |
| G0c · local continuation rule (Phase 2.13 kept method) | 54 (0) | 648,000 | 11,521 | 23.17 | 18.91 | 11.919 | 649 (43/54) | 321 | 66 | 0.181 | 0 | 0/312 |
| Gv · state-value transfer in the continuation rule | 54 (0) | 648,000 | 12,153 | 24.72 | 19.69 | 12.37 | 914 (44/54) | 370 | 95 | 0.203 | 0 | 0/376 |
| Gvs · Gv with shuffled classes (control) | 54 (0) | 648,000 | 12,283 | 22.13 | 18.02 | 11.607 | 583 (47/54) | 178 | 125 | 0.215 | 0 | 0/373 |

| contrast (paired by context × seed, cluster bootstrap, 95 %) | n | Δ distinct nodes | Δ transitions | Δ node AUC | Δ nodes @5 % | @10 % | @20 % | @50 % | Δ face changes | wins/ties/losses | Δ fixture-assisted | Δ flat→standing | Δ ticks to 80 % of U's nodes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Gv-G0c | 54 | +1.56 [+0.26, +2.89] (n = 54) | +0.78 [-1.24, +2.93] (n = 54) | +0.45 [-0.07, +0.99] (n = 54) | -0.06 [-0.20, +0.09] (n = 54) | -0.06 [-0.57, +0.50] (n = 54) | +0.39 [-0.35, +1.22] (n = 54) | +0.43 [-0.80, +1.76] (n = 54) | +4.91 [+1.81, +8.09] (n = 54) | 30/10/14 | +0.91 [-1.07, +3.02] (n = 54) | +0.54 [-0.33, +1.57] (n = 54) | +177.78 [-644.44, +1000.00] (n = 54) |
| Gv-Gvs | 54 | +2.59 [+1.02, +4.22] (n = 54) | +1.67 [+0.00, +3.33] (n = 54) | +0.76 [+0.06, +1.47] (n = 54) | -0.06 [-0.28, +0.15] (n = 54) | -0.04 [-0.33, +0.26] (n = 54) | +0.33 [-0.37, +1.04] (n = 54) | +0.98 [-0.63, +2.63] (n = 54) | +6.13 [+2.69, +9.43] (n = 54) | 31/10/13 | +3.56 [+1.48, +5.83] (n = 54) | -0.56 [-1.65, +0.44] (n = 54) | -555.56 [-1511.11, +422.22] (n = 54) |
| Gvs-G0c | 54 | -1.04 [-2.67, +0.59] (n = 54) | -0.89 [-2.93, +1.06] (n = 54) | -0.31 [-1.00, +0.43] (n = 54) | +0.00 [-0.24, +0.28] (n = 54) | -0.02 [-0.59, +0.65] (n = 54) | +0.06 [-0.96, +1.19] (n = 54) | -0.56 [-2.02, +1.00] (n = 54) | -1.22 [-3.46, +1.09] (n = 54) | 19/10/25 | -2.65 [-4.17, -1.11] (n = 54) | +1.09 [-0.02, +2.35] (n = 54) | +733.33 [-155.56, +1577.78] (n = 54) |
| G0c-U | 54 | +2.20 [+0.63, +3.78] (n = 54) | +2.37 [+0.61, +4.26] (n = 54) | +0.83 [+0.10, +1.57] (n = 54) | +0.02 [-0.46, +0.48] (n = 54) | +0.48 [-0.28, +1.22] (n = 54) | +0.57 [-0.44, +1.59] (n = 54) | +0.87 [-0.72, +2.33] (n = 54) | +3.74 [+1.31, +6.32] (n = 54) | 29/11/14 | +2.78 [+1.07, +4.57] (n = 54) | -0.32 [-1.13, +0.41] (n = 54) | -1311.11 [-2289.44, -355.56] (n = 54) |
| Gv-U | 54 | +3.76 [+2.31, +5.26] (n = 54) | +3.15 [+1.50, +5.00] (n = 54) | +1.28 [+0.64, +1.94] (n = 54) | -0.04 [-0.43, +0.33] (n = 54) | +0.43 [-0.22, +1.04] (n = 54) | +0.96 [+0.09, +1.85] (n = 54) | +1.30 [-0.13, +2.74] (n = 54) | +8.65 [+5.30, +12.22] (n = 54) | 35/8/11 | +3.69 [+1.81, +5.87] (n = 54) | +0.22 [-0.70, +1.19] (n = 54) | -1133.33 [-2244.44, -88.89] (n = 54) |


### Unseen categories (held-out tool category, held-out object instance and category; untouched seeds 21–23; DECISIONS 22)
![ood2](../../results/phase_2_14/figures/ood2.png)

### Statistics transfer on unseen categories (9 OOD contexts × 3 seeds = 27 pairs)
The statistic is estimated on the 18 primary contexts (seen tools and objects) and applied to contexts with a tool or object never seen by any source graph.

| arm | sessions (partial) | charged ticks | branches | distinct nodes (mean) | transitions (mean) | node-curve AUC | tool-induced settled face changes (sessions ≥ 1) | with fixture contact | flat → standing/edge | standing conversion | archive restores (in budget) | scenes wall-cut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| U · uniform play | 27 (0) | 324,000 | 6,414 | 21.48 | 18.0 | 11.193 | 235 (22/27) | 72 | 73 | 0.135 | 0 | 0/202 |
| G0c · local continuation rule (Phase 2.13 kept method) | 27 (0) | 324,000 | 6,204 | 25.3 | 21.63 | 13.163 | 369 (25/27) | 158 | 42 | 0.162 | 0 | 0/203 |
| Gv · state-value transfer in the continuation rule | 27 (0) | 324,000 | 6,346 | 24.48 | 19.56 | 12.756 | 313 (24/27) | 128 | 41 | 0.134 | 0 | 0/214 |
| Gvs · Gv with shuffled classes (control) | 27 (0) | 324,000 | 6,551 | 23.63 | 19.44 | 12.326 | 258 (25/27) | 85 | 64 | 0.157 | 0 | 0/232 |

| contrast (paired by context × seed, cluster bootstrap, 95 %) | n | Δ distinct nodes | Δ transitions | Δ node AUC | Δ nodes @5 % | @10 % | @20 % | @50 % | Δ face changes | wins/ties/losses | Δ fixture-assisted | Δ flat→standing | Δ ticks to 80 % of U's nodes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Gv-G0c | 27 | -0.81 [-2.89, +1.26] (n = 27) | -2.07 [-4.52, +0.22] (n = 27) | -0.41 [-1.24, +0.45] (n = 27) | -0.11 [-0.26, +0.04] (n = 27) | +0.15 [-0.30, +0.70] (n = 27) | -0.26 [-1.15, +0.59] (n = 27) | -1.00 [-2.63, +0.56] (n = 27) | -2.07 [-6.11, +2.11] (n = 27) | 13/1/13 | -1.11 [-4.07, +2.08] (n = 27) | -0.04 [-0.89, +0.85] (n = 27) | -44.44 [-1066.67, +888.89] (n = 27) |
| Gv-Gvs | 27 | +0.85 [-1.22, +2.74] (n = 27) | +0.11 [-1.96, +2.26] (n = 27) | +0.43 [-0.33, +1.14] (n = 27) | +0.07 [-0.18, +0.37] (n = 27) | +0.70 [+0.00, +1.44] (n = 27) | +0.56 [-0.26, +1.41] (n = 27) | -0.04 [-1.74, +1.63] (n = 27) | +2.04 [-1.11, +5.63] (n = 27) | 12/2/13 | +1.59 [-0.41, +4.15] (n = 27) | -0.85 [-1.89, +0.18] (n = 27) | -800.00 [-2355.56, +711.11] (n = 27) |
| Gvs-G0c | 27 | -1.67 [-3.93, +0.44] (n = 27) | -2.19 [-4.85, +0.37] (n = 27) | -0.84 [-1.79, +0.06] (n = 27) | -0.18 [-0.56, +0.15] (n = 27) | -0.56 [-1.48, +0.37] (n = 27) | -0.81 [-1.78, +0.07] (n = 27) | -0.96 [-3.08, +1.04] (n = 27) | -4.11 [-8.74, +0.04] (n = 27) | 9/6/12 | -2.70 [-5.48, -0.15] (n = 27) | +0.81 [-0.11, +1.85] (n = 27) | +755.56 [-400.00, +2000.00] (n = 27) |
| G0c-U | 27 | +3.81 [+1.41, +6.26] (n = 27) | +3.63 [+1.44, +5.85] (n = 27) | +1.97 [+1.10, +2.84] (n = 27) | +0.30 [-0.22, +0.78] (n = 27) | +0.63 [-0.30, +1.63] (n = 27) | +1.78 [+0.74, +3.00] (n = 27) | +3.33 [+1.70, +5.08] (n = 27) | +4.96 [+0.04, +10.48] (n = 27) | 15/3/9 | +3.19 [+0.74, +6.00] (n = 27) | -1.15 [-2.56, +0.19] (n = 27) | -2088.89 [-3155.56, -1111.11] (n = 27) |
| Gv-U | 27 | +3.00 [+0.44, +5.44] (n = 27) | +1.56 [-0.78, +3.74] (n = 27) | +1.56 [+0.55, +2.56] (n = 27) | +0.18 [-0.33, +0.70] (n = 27) | +0.78 [-0.15, +1.74] (n = 27) | +1.52 [+0.37, +2.74] (n = 27) | +2.33 [+0.33, +4.33] (n = 27) | +2.89 [-0.37, +6.70] (n = 27) | 17/2/8 | +2.07 [+0.30, +4.18] (n = 27) | -1.19 [-2.63, +0.26] (n = 27) | -2133.33 [-3288.89, -1111.11] (n = 27) |


## Experiment 3 — matched play data → world model → graph cache → MPC
### World models (identical recipe: c5w warm start, 600 steps, equal charged-tick data budgets)
![wm_err](../../results/phase_2_14/figures/wm_err.png)

Held-out set: U play of the 9 OOD contexts (seed 1), 499 rollouts; combined error = rotation / 30° + position / 3 cm (the task tolerances); 'no motion' = predicting that the object stays.

| class (n rollouts @30) | no motion: combined error @10 / @30 / @60 | c5w: combined error @10 / @30 / @60 | U: combined error @10 / @30 / @60 | G0c: combined error @10 / @30 / @60 | Gg: combined error @10 / @30 / @60 |
|---|---|---|---|---|---|
| tipped (25) | 2.718 / 6.945 / nan | 1.295 / 2.818 / nan | 1.423 / 2.918 / nan | 1.347 / 2.903 / nan | 1.297 / 2.749 / nan |
| fell back (15) | 1.070 / 1.675 / nan | 0.908 / 1.311 / nan | 0.883 / 1.289 / nan | 0.878 / 1.305 / nan | 0.906 / 1.212 / nan |
| slid (160) | 1.300 / 2.423 / 2.446 | 0.433 / 1.016 / 1.616 | 0.433 / 0.968 / 1.618 | 0.428 / 0.967 / 1.550 | 0.429 / 0.980 / 1.588 |
| stayed (95) | 0.360 / 0.390 / 0.374 | 0.237 / 0.533 / 0.891 | 0.232 / 0.492 / 0.814 | 0.230 / 0.477 / 0.801 | 0.236 / 0.536 / 0.850 |
| fixture contact (31) | 1.174 / 2.430 / 1.752 | 0.424 / 1.022 / 1.034 | 0.441 / 0.981 / 0.971 | 0.436 / 0.987 / 0.963 | 0.424 / 0.989 / 1.017 |
| all (295) | 1.107 / 2.113 / 1.518 | 0.454 / 1.028 / 1.377 | 0.460 / 0.996 / 1.326 | 0.451 / 0.990 / 1.279 | 0.451 / 0.999 / 1.327 |


### Closed-loop MPC (simulator-measured success, frozen manifest of 308 trials in 22 contexts)
![mpc](../../results/phase_2_14/figures/mpc.png)

| controller | recorded / requested | valid | success (rate) | graph candidates executed / decisions | mean plan ms | mean wall s |
|---|---|---|---|---|---|---|
| M_G0c | 308 / 308 | 276 | 135 (48.9 %) | 565 / 2940 | 428.9 | 82.9 |
| M_G0c_s1 | 308 / 308 | 279 | 143 (51.2 %) | 548 / 2924 | 487.9 | 97.3 |
| M_G0c_shuf | 176 / 308 | 156 | 38 (24.4 %) | 451 / 2196 | 442.6 | 111.4 |
| M_Gg | 308 / 308 | 276 | 138 (50.0 %) | 571 / 3074 | 334.9 | 65.6 |
| M_Gg_s1 | 308 / 308 | 276 | 142 (51.4 %) | 564 / 2965 | 402.1 | 75.7 |
| M_U | 308 / 308 | 275 | 137 (49.8 %) | 594 / 3037 | 351.3 | 71.1 |
| M_U_s1 | 308 / 308 | 278 | 140 (50.4 %) | 578 / 2933 | 314.1 | 63.5 |
| M_c5w | 176 / 308 | 156 | 39 (25.0 %) | 0 / 2280 | 499.9 | 126.9 |
| M_cacheG0c_wmU | 176 / 308 | 155 | 42 (27.1 %) | 440 / 2129 | 439.3 | 109.8 |
| M_cacheGg_wmG0c | 176 / 308 | 156 | 39 (25.0 %) | 461 / 2305 | 460.3 | 119.8 |
| M_none | 176 / 308 | 155 | 37 (23.9 %) | 0 / 2266 | 482.5 | 122.9 |
| M_r1m3h | 308 / 308 | 275 | 155 (56.4 %) | 0 / 2768 | 448.1 | 79.5 |

**Success by stratum (k/n, valid trials):**

| stratum | M_G0c | M_G0c_s1 | M_G0c_shuf | M_Gg | M_Gg_s1 | M_U | M_U_s1 | M_c5w | M_cacheG0c_wmU | M_cacheGg_wmG0c | M_none | M_r1m3h |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 135/276 | 143/279 | 38/156 | 138/276 | 142/276 | 137/275 | 140/278 | 39/156 | 42/155 | 39/156 | 37/155 | 155/275 |
| yaw | 72/87 | 71/87 | — | 68/87 | 72/86 | 68/86 | 73/86 | — | — | — | — | 74/88 |
| face | 19/87 | 25/88 | 22/87 | 22/87 | 24/87 | 22/87 | 21/88 | 24/88 | 22/87 | 27/88 | 22/87 | 21/84 |
| reposition | 27/34 | 30/34 | — | 30/34 | 29/34 | 29/34 | 26/34 | — | — | — | — | 34/34 |
| repose | 17/68 | 17/70 | 16/69 | 18/68 | 17/69 | 18/68 | 20/70 | 15/68 | 20/68 | 12/68 | 15/68 | 26/69 |
| face_repose | 36/155 | 42/158 | 38/156 | 40/155 | 41/156 | 40/155 | 41/158 | 39/156 | 42/155 | 39/156 | 37/155 | 47/153 |
| flat | 67/126 | 63/127 | 10/66 | 67/126 | 61/125 | 69/126 | 66/127 | 12/66 | 13/65 | 11/65 | 10/65 | 73/126 |
| tippable | 68/150 | 80/152 | 28/90 | 71/150 | 81/151 | 68/149 | 74/151 | 27/90 | 29/90 | 28/91 | 27/90 | 82/149 |
| primary | 182/376 | 180/378 | 56/214 | 192/376 | 184/374 | 188/374 | 190/376 | 56/216 | 64/216 | 50/214 | 58/214 | 212/374 |
| ood | 44/88 | 53/90 | 10/49 | 42/88 | 50/89 | 43/88 | 45/90 | 11/48 | 10/47 | 14/49 | 8/48 | 49/88 |
| ood_tool | 16/38 | 22/38 | 2/20 | 17/38 | 18/38 | 18/38 | 17/38 | 2/20 | 3/20 | 3/20 | 1/20 | 20/37 |
| ood_object_instance | 14/27 | 15/27 | 4/16 | 16/27 | 14/27 | 13/27 | 16/27 | 4/15 | 3/16 | 5/16 | 4/15 | 16/27 |
| ood_object_category | 14/23 | 16/25 | 4/13 | 9/23 | 18/24 | 12/23 | 12/25 | 5/13 | 4/11 | 6/13 | 3/13 | 13/24 |

**Paired contrasts:**

| contrast | stratum | n pairs | Δ success (pp, cluster bootstrap) | discordant (A only / B only) | McNemar p | rates A / B |
|---|---|---|---|---|---|---|
| M_G0c-M_U | all | 273 | -1.47 pp [-6.67, +3.23] (n = 273) | 22 / 26 | 0.6655 | 48.7 / 50.2 |
| M_G0c-M_U | face_repose | 153 | -3.27 pp [-9.52, +2.45] (n = 153) | 11 / 16 | 0.4421 | 22.9 / 26.1 |
| M_G0c-M_U | face | 86 | -4.65 pp [-11.90, +2.27] (n = 86) | 3 / 7 | 0.3438 | 20.9 / 25.6 |
| M_G0c-M_U | repose | 67 | -1.49 pp [-14.29, +9.52] (n = 67) | 8 / 9 | 1.0 | 25.4 / 26.9 |
| M_G0c-M_U | flat | 125 | -1.60 pp [-9.17, +5.65] (n = 125) | 6 / 8 | 0.7905 | 53.6 / 55.2 |
| M_G0c-M_U | tippable | 148 | -1.35 pp [-9.32, +6.25] (n = 148) | 16 / 18 | 0.8642 | 44.6 / 46.0 |
| M_G0c-M_U | primary | 186 | -2.15 pp [-8.70, +3.91] (n = 186) | 14 / 18 | 0.5966 | 48.4 / 50.5 |
| M_G0c-M_U | ood | 87 | +0.00 pp [-8.89, +6.10] (n = 87) | 8 / 8 | 1.0 | 49.4 / 49.4 |
| M_Gg-M_U | all | 274 | +0.36 pp [-4.09, +4.44] (n = 274) | 22 / 21 | 1.0 | 50.0 / 49.6 |
| M_Gg-M_U | face_repose | 154 | +0.65 pp [-6.49, +6.41] (n = 154) | 13 / 12 | 1.0 | 26.0 / 25.3 |
| M_Gg-M_U | face | 87 | +0.00 pp [-6.90, +5.81] (n = 87) | 6 / 6 | 1.0 | 25.3 / 25.3 |
| M_Gg-M_U | repose | 67 | +1.49 pp [-10.29, +12.12] (n = 67) | 7 / 6 | 1.0 | 26.9 / 25.4 |
| M_Gg-M_U | flat | 125 | -0.80 pp [-5.60, +3.88] (n = 125) | 6 / 7 | 1.0 | 53.6 / 54.4 |
| M_Gg-M_U | tippable | 149 | +1.34 pp [-5.30, +6.94] (n = 149) | 16 / 14 | 0.8555 | 47.0 / 45.6 |
| M_Gg-M_U | primary | 186 | +1.08 pp [-3.76, +5.53] (n = 186) | 13 / 11 | 0.8388 | 51.1 / 50.0 |
| M_Gg-M_U | ood | 88 | -1.14 pp [-10.23, +7.61] (n = 88) | 9 / 10 | 1.0 | 47.7 / 48.9 |
| M_Gg-M_G0c | all | 274 | +1.82 pp [-2.93, +6.45] (n = 274) | 23 / 18 | 0.5327 | 50.4 / 48.5 |
| M_Gg-M_G0c | face_repose | 153 | +3.92 pp [-1.31, +9.03] (n = 153) | 13 / 7 | 0.2632 | 26.1 / 22.2 |
| M_Gg-M_G0c | face | 86 | +4.65 pp [+0.00, +9.76] (n = 86) | 6 / 2 | 0.2891 | 25.6 / 20.9 |
| M_Gg-M_G0c | repose | 67 | +2.99 pp [-8.70, +12.86] (n = 67) | 7 / 5 | 0.7744 | 26.9 / 23.9 |
| M_Gg-M_G0c | flat | 125 | +0.80 pp [-6.72, +7.94] (n = 125) | 7 / 6 | 1.0 | 53.6 / 52.8 |
| M_Gg-M_G0c | tippable | 149 | +2.68 pp [-4.83, +8.75] (n = 149) | 16 / 12 | 0.5716 | 47.6 / 45.0 |
| M_Gg-M_G0c | primary | 187 | +3.21 pp [-2.60, +8.89] (n = 187) | 14 / 8 | 0.2863 | 51.3 / 48.1 |
| M_Gg-M_G0c | ood | 87 | -1.15 pp [-9.76, +6.52] (n = 87) | 9 / 10 | 1.0 | 48.3 / 49.4 |
| M_G0c-M_none | all | 153 | -1.31 pp [-9.03, +6.00] (n = 153) | 12 / 14 | 0.845 | 22.9 / 24.2 |
| M_G0c-M_none | face_repose | 153 | -1.31 pp [-9.03, +6.00] (n = 153) | 12 / 14 | 0.845 | 22.9 / 24.2 |
| M_G0c-M_none | face | 86 | -3.49 pp [-10.84, +3.49] (n = 86) | 5 / 8 | 0.5811 | 22.1 / 25.6 |
| M_G0c-M_none | repose | 67 | +1.49 pp [-9.38, +13.24] (n = 67) | 7 / 6 | 1.0 | 23.9 / 22.4 |
| M_G0c-M_none | flat | 64 | +0.00 pp [-11.32, +9.72] (n = 64) | 5 / 5 | 1.0 | 15.6 / 15.6 |
| M_G0c-M_none | tippable | 89 | -2.25 pp [-11.58, +7.89] (n = 89) | 7 / 9 | 0.8036 | 28.1 / 30.3 |
| M_G0c-M_none | primary | 106 | -2.83 pp [-11.43, +6.31] (n = 106) | 6 / 9 | 0.6072 | 24.5 / 27.4 |
| M_G0c-M_none | ood | 47 | +2.13 pp [-14.58, +13.64] (n = 47) | 6 / 5 | 1.0 | 19.1 / 17.0 |
| M_G0c-M_G0c_shuf | all | 154 | -1.30 pp [-6.83, +4.05] (n = 154) | 9 / 11 | 0.8238 | 23.4 / 24.7 |
| M_G0c-M_G0c_shuf | face_repose | 154 | -1.30 pp [-6.83, +4.05] (n = 154) | 9 / 11 | 0.8238 | 23.4 / 24.7 |
| M_G0c-M_G0c_shuf | face | 86 | -3.49 pp [-7.14, +0.00] (n = 86) | 1 / 4 | 0.375 | 22.1 / 25.6 |
| M_G0c-M_G0c_shuf | repose | 68 | +1.47 pp [-10.53, +13.85] (n = 68) | 8 / 7 | 1.0 | 25.0 / 23.5 |
| M_G0c-M_G0c_shuf | flat | 65 | +0.00 pp [-9.23, +8.06] (n = 65) | 4 / 4 | 1.0 | 15.4 / 15.4 |
| M_G0c-M_G0c_shuf | tippable | 89 | -2.25 pp [-10.42, +5.68] (n = 89) | 5 / 7 | 0.7744 | 29.2 / 31.5 |
| M_G0c-M_G0c_shuf | primary | 106 | -1.89 pp [-9.62, +5.66] (n = 106) | 5 / 7 | 0.7744 | 24.5 / 26.4 |
| M_G0c-M_G0c_shuf | ood | 48 | +0.00 pp [-5.88, +6.12] (n = 48) | 4 / 4 | 1.0 | 20.8 / 20.8 |
| M_cacheG0c_wmU-M_U | all | 154 | +1.30 pp [-4.05, +6.10] (n = 154) | 15 / 13 | 0.8506 | 27.3 / 26.0 |
| M_cacheG0c_wmU-M_U | face_repose | 154 | +1.30 pp [-4.05, +6.10] (n = 154) | 15 / 13 | 0.8506 | 27.3 / 26.0 |
| M_cacheG0c_wmU-M_U | face | 87 | +0.00 pp [-6.98, +7.95] (n = 87) | 7 / 7 | 1.0 | 25.3 / 25.3 |
| M_cacheG0c_wmU-M_U | repose | 67 | +2.99 pp [-7.69, +12.86] (n = 67) | 8 / 6 | 0.7905 | 29.8 / 26.9 |
| M_cacheG0c_wmU-M_U | flat | 64 | +0.00 pp [-9.38, +8.20] (n = 64) | 6 / 6 | 1.0 | 20.3 / 20.3 |
| M_cacheG0c_wmU-M_U | tippable | 90 | +2.22 pp [-5.56, +10.00] (n = 90) | 9 / 7 | 0.8036 | 32.2 / 30.0 |
| M_cacheG0c_wmU-M_U | primary | 107 | +0.93 pp [-5.83, +7.08] (n = 107) | 9 / 8 | 1.0 | 29.9 / 29.0 |
| M_cacheG0c_wmU-M_U | ood | 47 | +2.13 pp [-4.76, +8.70] (n = 47) | 6 / 5 | 1.0 | 21.3 / 19.1 |
| M_cacheGg_wmG0c-M_G0c | all | 154 | +2.60 pp [-4.46, +9.68] (n = 154) | 15 / 11 | 0.5572 | 25.3 / 22.7 |
| M_cacheGg_wmG0c-M_G0c | face_repose | 154 | +2.60 pp [-4.46, +9.68] (n = 154) | 15 / 11 | 0.5572 | 25.3 / 22.7 |
| M_cacheGg_wmG0c-M_G0c | face | 87 | +9.20 pp [+2.27, +18.39] (n = 87) | 11 / 3 | 0.0574 | 31.0 / 21.8 |
| M_cacheGg_wmG0c-M_G0c | repose | 67 | -5.97 pp [-17.19, +4.41] (n = 67) | 4 / 8 | 0.3877 | 17.9 / 23.9 |
| M_cacheGg_wmG0c-M_G0c | flat | 64 | +3.12 pp [-5.88, +13.64] (n = 64) | 5 / 3 | 0.7266 | 17.2 / 14.1 |
| M_cacheGg_wmG0c-M_G0c | tippable | 90 | +2.22 pp [-8.11, +11.46] (n = 90) | 10 / 8 | 0.8145 | 31.1 / 28.9 |
| M_cacheGg_wmG0c-M_G0c | primary | 106 | +0.00 pp [-7.77, +7.77] (n = 106) | 8 / 8 | 1.0 | 23.6 / 23.6 |
| M_cacheGg_wmG0c-M_G0c | ood | 48 | +8.33 pp [-4.26, +23.91] (n = 48) | 7 / 3 | 0.3438 | 29.2 / 20.8 |
| M_none-M_c5w | all | 155 | -1.29 pp [-6.67, +4.35] (n = 155) | 7 / 9 | 0.8036 | 23.9 / 25.2 |
| M_none-M_c5w | face_repose | 155 | -1.29 pp [-6.67, +4.35] (n = 155) | 7 / 9 | 0.8036 | 23.9 / 25.2 |
| M_none-M_c5w | face | 87 | -2.30 pp [-6.90, +2.27] (n = 87) | 2 / 4 | 0.6875 | 25.3 / 27.6 |
| M_none-M_c5w | repose | 68 | +0.00 pp [-9.59, +10.00] (n = 68) | 5 / 5 | 1.0 | 22.1 / 22.1 |
| M_none-M_c5w | flat | 65 | -3.08 pp [-9.72, +4.69] (n = 65) | 2 / 4 | 0.6875 | 15.4 / 18.5 |
| M_none-M_c5w | tippable | 90 | +0.00 pp [-6.45, +5.68] (n = 90) | 5 / 5 | 1.0 | 30.0 / 30.0 |
| M_none-M_c5w | primary | 107 | +0.93 pp [-6.54, +8.26] (n = 107) | 7 / 6 | 1.0 | 27.1 / 26.2 |
| M_none-M_c5w | ood | 48 | -6.25 pp [-12.50, -1.96] (n = 48) | 0 / 3 | 0.25 | 16.7 / 22.9 |
| M_cacheG0c_wmU-M_G0c | all | 154 | +4.55 pp [+0.00, +9.03] (n = 154) | 13 / 6 | 0.1671 | 27.3 / 22.7 |
| M_cacheG0c_wmU-M_G0c | face_repose | 154 | +4.55 pp [+0.00, +9.03] (n = 154) | 13 / 6 | 0.1671 | 27.3 / 22.7 |
| M_cacheG0c_wmU-M_G0c | face | 86 | +4.65 pp [+0.00, +10.47] (n = 86) | 7 / 3 | 0.3438 | 25.6 / 20.9 |
| M_cacheG0c_wmU-M_G0c | repose | 68 | +4.41 pp [-4.62, +13.70] (n = 68) | 6 / 3 | 0.5078 | 29.4 / 25.0 |
| M_cacheG0c_wmU-M_G0c | flat | 65 | +4.62 pp [-1.59, +11.48] (n = 65) | 4 / 1 | 0.375 | 20.0 / 15.4 |
| M_cacheG0c_wmU-M_G0c | tippable | 89 | +4.49 pp [-3.49, +12.50] (n = 89) | 9 / 5 | 0.424 | 32.6 / 28.1 |
| M_cacheG0c_wmU-M_G0c | primary | 107 | +5.61 pp [-0.89, +11.82] (n = 107) | 9 / 3 | 0.146 | 29.9 / 24.3 |
| M_cacheG0c_wmU-M_G0c | ood | 47 | +2.13 pp [+0.00, +6.82] (n = 47) | 4 / 3 | 1.0 | 21.3 / 19.1 |
| M_Gg-M_r1m3h | all | 272 | -5.51 pp [-9.45, -2.19] (n = 272) | 9 / 24 | 0.0135 | 50.4 / 55.9 |
| M_Gg-M_r1m3h | face_repose | 151 | -3.97 pp [-8.84, +1.34] (n = 151) | 5 / 11 | 0.2101 | 25.8 / 29.8 |
| M_Gg-M_r1m3h | face | 83 | +1.20 pp [-3.80, +6.17] (n = 83) | 3 / 2 | 1.0 | 25.3 / 24.1 |
| M_Gg-M_r1m3h | repose | 68 | -10.29 pp [-17.81, -1.61] (n = 68) | 2 / 9 | 0.0654 | 26.5 / 36.8 |
| M_Gg-M_r1m3h | flat | 125 | -4.00 pp [-8.80, +0.79] (n = 125) | 3 / 8 | 0.2266 | 53.6 / 57.6 |
| M_Gg-M_r1m3h | tippable | 147 | -6.80 pp [-13.92, +0.00] (n = 147) | 6 / 16 | 0.0525 | 47.6 / 54.4 |
| M_Gg-M_r1m3h | primary | 185 | -4.32 pp [-7.98, -1.05] (n = 185) | 5 / 13 | 0.0963 | 51.9 / 56.2 |
| M_Gg-M_r1m3h | ood | 87 | -8.05 pp [-16.87, +0.00] (n = 87) | 4 / 11 | 0.1185 | 47.1 / 55.2 |
| M_G0c-M_r1m3h | all | 272 | -7.35 pp [-12.64, -2.23] (n = 272) | 13 / 33 | 0.0045 | 49.3 / 56.6 |
| M_G0c-M_r1m3h | face_repose | 151 | -7.95 pp [-13.61, -2.05] (n = 151) | 7 / 19 | 0.029 | 23.2 / 31.1 |
| M_G0c-M_r1m3h | face | 83 | -3.61 pp [-12.20, +4.71] (n = 83) | 4 / 7 | 0.5488 | 21.7 / 25.3 |
| M_G0c-M_r1m3h | repose | 68 | -13.24 pp [-21.92, -4.48] (n = 68) | 3 / 12 | 0.0352 | 25.0 / 38.2 |
| M_G0c-M_r1m3h | flat | 125 | -4.80 pp [-11.48, +1.81] (n = 125) | 5 / 11 | 0.2101 | 53.6 / 58.4 |
| M_G0c-M_r1m3h | tippable | 147 | -9.52 pp [-16.76, -1.26] (n = 147) | 8 / 22 | 0.0161 | 45.6 / 55.1 |
| M_G0c-M_r1m3h | primary | 185 | -7.57 pp [-14.29, -1.08] (n = 185) | 8 / 22 | 0.0161 | 49.2 / 56.8 |
| M_G0c-M_r1m3h | ood | 87 | -6.90 pp [-15.12, +2.41] (n = 87) | 5 / 11 | 0.2101 | 49.4 / 56.3 |
| M_U-M_r1m3h | all | 271 | -6.27 pp [-11.40, -1.46] (n = 271) | 13 / 30 | 0.0137 | 49.8 / 56.1 |
| M_U-M_r1m3h | face_repose | 151 | -5.30 pp [-11.73, +2.63] (n = 151) | 8 / 16 | 0.1516 | 25.2 / 30.5 |
| M_U-M_r1m3h | face | 83 | +0.00 pp [-7.41, +8.54] (n = 83) | 6 / 6 | 1.0 | 24.1 / 24.1 |
| M_U-M_r1m3h | repose | 68 | -11.76 pp [-20.97, +0.00] (n = 68) | 2 / 10 | 0.0386 | 26.5 / 38.2 |
| M_U-M_r1m3h | flat | 125 | -3.20 pp [-8.21, +2.40] (n = 125) | 6 / 10 | 0.4545 | 55.2 / 58.4 |
| M_U-M_r1m3h | tippable | 146 | -8.90 pp [-16.20, -0.82] (n = 146) | 7 / 20 | 0.0192 | 45.2 / 54.1 |
| M_U-M_r1m3h | primary | 184 | -5.98 pp [-11.58, +0.00] (n = 184) | 8 / 19 | 0.0522 | 50.5 / 56.5 |
| M_U-M_r1m3h | ood | 87 | -6.90 pp [-17.44, +2.30] (n = 87) | 5 / 11 | 0.2101 | 48.3 / 55.2 |
| M_r1m3h-M_c5w | all | 152 | +6.58 pp [+0.00, +12.66] (n = 152) | 18 / 8 | 0.0755 | 30.9 / 24.3 |
| M_r1m3h-M_c5w | face_repose | 152 | +6.58 pp [+0.00, +12.66] (n = 152) | 18 / 8 | 0.0755 | 30.9 / 24.3 |
| M_r1m3h-M_c5w | face | 84 | -1.19 pp [-8.05, +5.88] (n = 84) | 5 / 6 | 1.0 | 25.0 / 26.2 |
| M_r1m3h-M_c5w | repose | 68 | +16.18 pp [+7.25, +24.66] (n = 68) | 13 / 2 | 0.0074 | 38.2 / 22.1 |
| M_r1m3h-M_c5w | flat | 65 | +4.62 pp [-1.61, +11.11] (n = 65) | 5 / 2 | 0.4531 | 23.1 / 18.5 |
| M_r1m3h-M_c5w | tippable | 87 | +8.05 pp [-1.37, +16.30] (n = 87) | 13 / 6 | 0.1671 | 36.8 / 28.7 |
| M_r1m3h-M_c5w | primary | 105 | +7.62 pp [+1.83, +13.64] (n = 105) | 11 / 3 | 0.0574 | 33.3 / 25.7 |
| M_r1m3h-M_c5w | ood | 47 | +4.26 pp [-11.63, +18.75] (n = 47) | 7 / 5 | 0.7744 | 25.5 / 21.3 |


## Extension — closed-loop success on the Phase 2.10b official benchmark (user request, target 80 %; DECISIONS 18, 19, 23)
The 80 % target is not reached and, with the current primitives, cannot be: face-change goals (support-face reorientation and repose) succeed in 5–33 % of trials for every controller, because the generated contacts press the top face and the objects do not tip; 119 of 194 failures of the best controller are 'face change missed'. The frozen controllers were evaluated in Phase 2.10b; r1_m3h was previously run on a declared subset and is completed on the full matrix here; the side-contact filter was a targeted attempt on the face strata.

| controller | valid trials | all | reorientation yaw | reorientation face | reposition | repose yaw | repose face | with fixture | without |
|---|---|---|---|---|---|---|---|---|---|
| c10b_m0 · frozen Phase 2.10b controller | 955 | 566/955 (59.3 %) | 156/175 (89.1 %) | 48/177 (27.1 %) | 261/300 (87.0 %) | 93/153 (60.8 %) | 8/150 (5.3 %) | 374/640 (58.4 %) | 192/315 (61.0 %) |
| ours210 · frozen Phase 2.10 controller (2.10b protocol) | 955 | 571/955 (59.8 %) | 166/177 (93.8 %) | 50/177 (28.2 %) | 262/298 (87.9 %) | 85/153 (55.6 %) | 8/150 (5.3 %) | 379/641 (59.1 %) | 192/314 (61.2 %) |
| r1_m3h · value-ranked proposals + hold (best post-hoc, full matrix completed in this phase) | 957 | 621/957 (64.9 %) | 160/176 (90.9 %) | 54/176 (30.7 %) | 287/300 (95.7 %) | 106/152 (69.7 %) | 14/153 (9.2 %) | 415/640 (64.8 %) | 206/317 (65.0 %) |
| r1_m3h + side-contact filter (face strata only, stopped for futility) | 142 | 30/142 (21.1 %) | — | 24/82 (29.3 %) | — | — | 6/60 (10.0 %) | 18/91 (19.8 %) | 12/51 (23.5 %) |

Paired on the overlapping valid face-stratum trials (137): r1_m3h__side-r1_m3h -0.7 pp [-6.3, +4.8], discordant 9 / 10, McNemar p = 1.0; rates 21.2 / 21.9 %.


## Failures and limitations
See `FAILURES_214.md` (five contexts have no valid MPC goal layouts; archive restoration is not real-robot executable; CPU-only training).

## Reproduction
`HANDOFF_214.md` lists one resume command per stage; every session, trial and model is rebuilt from files on disk. Records: `results/phase_2_14/play/<arm>/s<seed>/<ctx>/` (index, graph, rec, trace, dlog, ticks, states, archive), `pilot/`, `transfer/`, `wm/`, `wm_err/`, `mpc/<ctrl>/<trial>.json`, `videos/`.
