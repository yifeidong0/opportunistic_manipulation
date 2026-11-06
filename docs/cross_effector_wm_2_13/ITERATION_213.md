# Phase 2.13 — method iteration after the closed phase (post hoc, in place)

Updated 2026-11-06 06:31 CET. **Status: round 1 RUNNING (203 of 270 sessions complete, queue `bdex-q213_iter`); iteration confirmation seed 31 RUNNING since 06:30 (queue `bdex-q213_conf2a`, 4 units); seed 32 follows when round 1 frees the machine.** The pre-registered result of the phase (RESULTS_213.md, VERDICT_213.json) is unchanged; everything on this page is post hoc and labelled as such.

## Why
The user asked at 05:28 to keep iterating and ablating the method to make its performance better, with time left before the 09:59 deadline. The phase's evidence: the state-aware graph policy (G0) raises rare tool-induced support-face changes (+1.02 per session pooled, 134 pairs) but not state coverage; the state-blind frozen atlas (S) raises coverage (+1.82 nodes vs U) but not face changes; mapped source edges (G1) add nothing. The highest-value next steps are therefore (a) a hybrid that combines the atlas's proposals with the graph's state-aware selection, (b) an ablation of G0's two mechanisms, and (c) two free analyses of the existing records that locate where transfer and graph-MPC can act at all.

## Free analyses of the existing records (done 05:40; scripts `scripts/v213/mpc_start213.py`, `scripts/v213/coldstart213.py`; copies `MPC_BY_START_213.json`, `COLDSTART_213.json`)

**Graph-MPC by measured start state.** Every MPC trial's start node was computed from the first logged object pose (gravity cell, geometric tipping ease; flat = ease < 1, tippable = ease ≥ 1), same binning as the play graphs.

| stratum | start | n pairs | M0 baseline | M1 graph-MPC | M1 − M0 (95 % CI) | M2 shuffled | M3 trust |
|---|---|---|---|---|---|---|---|
| support-face goals | flat | 25 | 0/25 | 0/25 | 0 [0, 0] | 0/25 | 0/25 |
| support-face goals | tippable | 28 | 5/28 | 6/28 | +0.036 [−0.107, +0.214] | 5/28 | 5/28 |
| all goals | flat | 57 | 19/57 | 22/57 | +0.053 [−0.053, +0.158] | — | — |
| all goals | tippable | 57 | 21/57 | 23/57 | +0.035 [−0.070, +0.140] | — | — |
| yaw goals | any | 44 | 24/44 | 26/44 | +0.045 [−0.091, +0.182] | — | — |
| repose | any | 43 | 6/43 | 5/43 | −0.023 [−0.116, +0.070] | — | — |

Reading: **no controller changes a support face from a flat start (0 of 25 for all four)**; the graph has no verified flat-to-standing edges to offer (0.3 % of play branches), so H3 could never have shown a gain on half of its face stratum. From tippable starts the baseline already succeeds 18 % and the graph candidates add one trial. The planning question is bounded by the primitive set's physical capability, not by proposal ranking.

**Cold-start transfer (first part of each session, where the own graph is empty).** Paired over the 78 (seed, non-anchor context) sessions of seeds 1–3:

| contrast | nodes @5 % budget | @10 % | @20 % | @50 % | first face change (ticks, censored) | sessions with any face change |
|---|---|---|---|---|---|---|
| G1 − G0 | 0.00 [−0.27, +0.27] | **+0.33 [+0.08, +0.59]** | +0.28 [−0.05, +0.62] | +0.08 [−0.44, +0.59] | +124 [−106, +357] | 0.385 vs 0.423 |
| G1 − G1s (shuffled) | +0.06 [−0.14, +0.28] | +0.27 [0.00, +0.55] | **+0.40 [+0.06, +0.74]** | +0.36 [−0.21, +0.95] | +131 [−71, +345] | 0.385 vs 0.436 |
| S − U | 0.00 [−0.26, +0.27] | **+0.54 [+0.23, +0.85]** | **+0.73 [+0.36, +1.10]** | +0.53 [−0.09, +1.15] | +140 [−125, +408] | 0.462 vs 0.462 |
| G0 − U | −0.05 [−0.28, +0.17] | −0.09 [−0.36, +0.18] | −0.14 [−0.47, +0.19] | −0.30 [−0.91, +0.30] | +234 [+23, +448] | 0.423 vs 0.462 |

Reading: mapped source edges do give a small **early** coverage advantage (about a third of a node at 10–20 % of the budget) over both the own graph and the shuffled control, which vanishes by half the budget; they do not bring the first face change earlier (if anything later). The atlas's early coverage advantage is twice as large and also fades. G0 reaches its first face change *later* than U while producing more of them in total: it chains into standing states rather than hitting them early.

## Round 1 (development seeds 11–12, all 27 contexts, design budgets; RUNNING)
Code: `scripts/v213/play213.py` (arms added), snapshot `results/phase_2_13/snap/s3` (imports its own `src`; `docs`/`assets` links); records `results/phase_2_13/iter/<arm>/s<seed>/<ctx>/`. Every arm of this round runs under the same conditions: snapshot s3, scene wall cap raised from 150 s to 300 s (`--scene-limit 300`, to remove the load confound of FAILURES_213), 10 units in parallel, seeds 11–12. U and G0 are re-run here so that every contrast is matched (the frozen records of seeds 1–3 / 21–22 are not mixed in).

| arm | proposals (pool) | labelled set (K = 8 of ≤ 30 feasible) | continuation (state to resume from) | question |
|---|---|---|---|---|
| U | 2.10b mixture | uniform random | random settled branch | baseline |
| G0 | mixture + 2 own-edge retries | 3 uniform + 2 bridge + 2 frontier + novelty | G0 value (novelty + tipping ease + fixture − not settled), ε = 0.2 | kept method |
| **GS** (new) | **frozen-atlas top-2 per target mode (2.12 Ez pool) + mixture + 2 own-edge retries** | G0 | G0 | does the atlas's proposal coverage add to the graph's state-aware selection? |
| **G0c** (ablation) | mixture (no own-edge retries) | uniform random | G0 | is the face-change gain carried by the continuation rule alone? |
| **G0l** (ablation) | mixture + 2 own-edge retries | G0 | random settled branch | …or by the labelled-set selection alone? |

Primary metrics (analyze213.py, identical charged-tick truncation): distinct nodes, distinct transitions, tool-induced settled face changes, AUC of the discovery curve; paired by (context, seed), cluster bootstrap, 54 pairs per contrast. Stated expectations before the data: GS ≥ U + 1.0 nodes (the atlas effect) **and** GS ≥ G0 − 0.5 face changes; G0c carries most of the face-change gain (the log mining showed the chaining into tippable states is what produces tips), G0l little. **Decision rule (fixed now): GS goes to a confirmation on untouched seeds 31–32 (vs U and G0, all contexts) only if both conditions hold on seeds 11–12; the ablations are reported, not confirmed.** Smoke tests of the three arms passed at 05:34 (one scene each, routing verified from the proposal sources and continuation values in the traces).

Resume (rebuilds the remaining work from index.json files; finished contexts are skipped):

    python scripts/v213/jobs213.py play --seeds 11 12 --arms U G0 GS G0c G0l --root results/phase_2_13/iter --snap s3 --tag i --scene-limit 300 && cp jobs/p213_play.txt jobs/p213_iter.txt && scripts/guard/launch.sh q213_iter 1G -- python scripts/guard/queue.py jobs/p213_iter.txt --parallel 10 --global-prefix p213_i --min-free-gb 8
    python scripts/v213/analyze213.py --root results/phase_2_13/iter --arms U G0 GS G0c G0l --seeds 11 12 --out results/phase_2_13/summary_iter.json

## Results of round 1 (PARTIAL, 203 of 270 sessions complete at 2026-11-06 06:31 CET; the table is regenerated from `results/phase_2_13/summary_iter.json`)
Sessions are compared at identical charged ticks; a pair exists where both arms completed the same (context, seed). 0 of 508 scenes were cut by the 300-s wall cap (the confound of the frozen runs is gone in this round).

| arm | sessions | charged ticks | distinct nodes (mean) | transitions (mean) | tool-induced settled face changes (sessions with ≥ 1) | with fixture contact | decisions in tip-ease ≥ 1 states |
|---|---|---|---|---|---|---|---|
| U | 43 | 188,000 | 12.72 | 9.42 | 188 (21/43) | 102 | 273/573 |
| G0 | 41 | 180,000 | 14.63 | 10.93 | 234 (22/41) | 131 | 296/546 |
| GS | 38 | 168,000 | 14.92 | 10.47 | 215 (19/38) | 128 | 279/491 |
| G0c | 42 | 184,000 | 13.93 | 10.24 | 237 (21/42) | 140 | 284/546 |
| G0l | 39 | 172,000 | 13.72 | 10.03 | 197 (21/39) | 106 | 260/532 |

| contrast (paired by context × seed, cluster bootstrap) | Δ distinct nodes | Δ transitions | Δ tool-induced face changes | wins / ties / losses (face changes) |
|---|---|---|---|---|
| G0-U | +1.85 [+0.66, +3.07] (n = 41) | +1.34 [+0.10, +2.73] (n = 41) | +1.12 [-0.15, +2.54] (n = 41) | 17/15/9 |
| GS-U | +1.90 [+0.55, +3.26] (n = 38) | +0.76 [-0.18, +1.76] (n = 38) | +1.16 [-0.40, +2.71] (n = 38) | 14/15/9 |
| GS-G0 | +0.21 [-0.92, +1.40] (n = 38) | -0.60 [-1.82, +0.63] (n = 38) | -0.21 [-1.71, +1.45] (n = 38) | 10/16/12 |
| G0c-U | +1.29 [-0.02, +2.66] (n = 41) | +0.81 [-0.39, +1.90] (n = 41) | +1.20 [-0.29, +2.68] (n = 41) | 13/19/9 |
| G0l-U | +0.77 [-0.41, +2.00] (n = 39) | +0.26 [-0.92, +1.31] (n = 39) | +0.26 [-0.72, +1.23] (n = 39) | 11/18/10 |
| G0c-G0 | -0.56 [-1.80, +0.71] (n = 41) | -0.54 [-1.73, +0.58] (n = 41) | +0.07 [-1.20, +1.42] (n = 41) | 13/16/12 |
| G0l-G0 | -1.10 [-2.46, +0.23] (n = 39) | -1.15 [-2.59, +0.13] (n = 39) | -0.95 [-2.05, +0.08] (n = 39) | 10/16/13 |
| G0l-G0c | -0.74 [-2.18, +0.61] (n = 39) | -0.67 [-1.90, +0.61] (n = 39) | -1.03 [-2.51, +0.39] (n = 39) | 7/18/14 |

Reading so far (partial, will be replaced by the final table): (1) on these seeds and without the wall-cap confound, **G0 gains coverage as well as face changes** over U (+1.85 nodes, +1.34 transitions, +1.12 face changes), unlike the frozen runs (+0.30 nodes); whether the coverage gain is a property of the 300-s cap or of these seeds is what the untouched-seed confirmation will tell. (2) **GS adds nothing over G0** (nodes +0.21, face changes −0.21): the atlas's proposals do not add to the graph's state-aware selection; the GS − U gains mirror G0 − U. (3) **The continuation rule alone (G0c) carries the face-change gain** (G0c − G0 +0.07 face changes; G0c − U +1.20) and most of the coverage; **the labelled-set selection alone (G0l) does little** (G0l − U +0.26 face changes, G0l − G0 −0.95). The decision rule for GS (≥ +1.0 nodes vs U, > −0.5 face changes vs G0) is met on the partial data, but the informative confirmation is now whether G0 / G0c's coverage gain replicates on untouched seeds.

## Decisions
- 05:33 (DECISIONS 14): run round 1 as above; GS confirmation only under the stated rule; the ablations are informative either way.
- 06:30 (DECISIONS 15): with 203 of 270 round-1 sessions in and the rule met, the iteration confirmation was started on untouched seed 31 immediately (U, G0, GS, G0c; root `results/phase_2_13/conf2`, tag c2, same snapshot s3 and 300-s cap, 4 units so that round 1 is not slowed), seed 32 to follow when round 1 finishes. G0c is included because, if it replicates, the simplest mechanism (continuation rule only) is the one to carry forward. The rule will be re-checked on the full round-1 data; if it fails there, the GS confirmation is reported as not kept.

Resume of the confirmation: `python scripts/v213/jobs213.py play --seeds 31 32 --arms U G0 GS G0c --root results/phase_2_13/conf2 --snap s3 --tag c2 --scene-limit 300 && cp jobs/p213_play.txt jobs/p213_conf2.txt && scripts/guard/launch.sh q213_conf2 1G -- python scripts/guard/queue.py jobs/p213_conf2.txt --parallel 8 --global-prefix p213_c2 --min-free-gb 8`; analysis `python scripts/v213/analyze213.py --root results/phase_2_13/conf2 --arms U G0 GS G0c --seeds 31 32 --out results/phase_2_13/summary_conf2.json`.
