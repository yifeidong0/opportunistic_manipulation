# Phase 2.13 — method iteration after the closed phase (post hoc, in place)

Updated 2026-11-06 08:10 CET. **Status: ITERATION COMPLETE — round 1 (06:53) and the confirmation on untouched seeds 31–33 (08:06) are final; same-scene videos rendered and QA-passed; page republished as version 4 at 2026-11-06 08:55 CET (https://claude.ai/artifact/5J7QZkaofaVn8X5FgbfDp9; versions 1-3 had broken video links, FAILURES_213).** The pre-registered result of the phase (RESULTS_213.md, VERDICT_213.json) is unchanged; everything on this page is post hoc and labelled as such.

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

## Results of round 1 (FINAL, 270 of 270 sessions, analysed 2026-11-06 06:56 CET; `results/phase_2_13/summary_iter.json`, figure `figures/iter.png`)
Sessions are compared at identical charged ticks (edges beyond the context budget are dropped); every contrast is paired by (context, seed) over the 54 pairs of seeds 11–12 × 27 contexts, cluster bootstrap (2,000 resamples), 95 % intervals. **0 of 681 scenes were cut by the 300-s wall cap**, so the load confound of the frozen runs is absent here ("short scenes" below are scenes that ended before 6 decisions for a physical reason: no feasible proposal or no settled branch end).

| arm | sessions | charged ticks | executed branches | distinct nodes (mean) | transitions (mean) | tool-induced settled face changes (sessions with ≥ 1) | with fixture contact | decisions in tip-ease ≥ 1 states | short scenes |
|---|---|---|---|---|---|---|---|---|---|
| U | 54 | 232,000 | 3,626 | 12.3 | 9.11 | 229 (27/54) | 107 | 338/708 | 67/153 |
| G0 | 54 | 232,000 | 3,745 | 13.93 | 10.28 | 292 (28/54) | 141 | 373/712 | 27/133 |
| GS | 54 | 232,000 | 3,687 | 13.83 | 9.7 | 254 (25/54) | 157 | 363/682 | 4/115 |
| G0c | 54 | 232,000 | 3,619 | 13.65 | 10.06 | 298 (27/54) | 167 | 361/694 | 55/142 |
| G0l | 54 | 232,000 | 3,711 | 12.57 | 9.06 | 241 (26/54) | 109 | 350/735 | 32/138 |

| contrast | n pairs | Δ distinct nodes | Δ transitions | Δ node-curve AUC | Δ tool-induced face changes | wins / ties / losses | Δ fixture-assisted |
|---|---|---|---|---|---|---|---|
| G0-U | 54 | +1.63 [+0.67, +2.65] | +1.17 [+0.15, +2.26] | +0.46 [-0.19, +1.17] | +1.17 [+0.06, +2.28] | 21/21/12 | +0.63 [-0.04, +1.35] |
| GS-U | 54 | +1.54 [+0.43, +2.59] | +0.59 [-0.33, +1.54] | +0.51 [-0.15, +1.13] | +0.46 [-1.07, +2.04] | 17/23/14 | +0.93 [+0.02, +2.15] |
| G0c-U | 54 | +1.35 [+0.18, +2.58] | +0.94 [-0.15, +2.00] | +0.66 [+0.01, +1.33] | +1.28 [+0.02, +2.57] | 18/25/11 | +1.11 [-0.04, +2.13] |
| G0l-U | 54 | +0.28 [-0.63, +1.30] | -0.06 [-0.96, +0.83] | +0.10 [-0.54, +0.75] | +0.22 [-0.56, +0.98] | 14/26/14 | +0.04 [-0.63, +0.70] |
| GS-G0 | 54 | -0.09 [-1.09, +0.81] | -0.57 [-1.56, +0.43] | +0.05 [-0.58, +0.62] | -0.70 [-2.22, +0.76] | 13/24/17 | +0.30 [-0.65, +1.43] |
| G0c-G0 | 54 | -0.28 [-1.44, +0.85] | -0.22 [-1.28, +0.81] | +0.20 [-0.42, +0.84] | +0.11 [-0.91, +1.26] | 16/21/17 | +0.48 [-0.41, +1.33] |
| G0l-G0 | 54 | -1.35 [-2.39, -0.33] | -1.22 [-2.28, -0.22] | -0.36 [-0.91, +0.20] | -0.94 [-1.80, -0.17] | 11/25/18 | -0.59 [-1.39, +0.20] |
| G0l-G0c | 54 | -1.07 [-2.26, +0.04] | -1.00 [-2.04, +0.00] | -0.56 [-1.21, +0.12] | -1.06 [-2.24, +0.02] | 8/27/19 | -1.07 [-2.19, +0.15] |

**Reading.**
1. **G0 gains coverage as well as rare events on these seeds**: +1.63 nodes [+0.67, +2.65], +1.17 transitions [+0.15, +2.26], +1.17 face changes [+0.06, +2.28] over U at equal charged ticks. In the frozen runs (seeds 1–3, 150-s cap) the coverage gain was +0.35 [−0.43, +1.09]; the two candidate explanations are the seeds and the wall cap (a cut scene restarts from a fresh pose, which breaks exactly the chains the continuation rule builds). The untouched-seed confirmation (same 300-s cap) separates them only partly: if the gain replicates there, the cap is the likelier cause.
2. **GS (atlas proposals added) does not improve on G0**: nodes −0.09 [−1.09, +0.82], face changes −0.70 [−2.22, +0.76]; its gains over U (+1.54 nodes, +0.46 face changes, +0.93 fixture-assisted) mirror G0's. The decision rule of DECISIONS 14 (≥ +1.0 nodes vs U **and** > −0.5 face changes vs G0) is **not met** (−0.70), so **GS is not kept**; its confirmation sessions on seeds 31–32 (already running when the full data arrived) are reported as a confirmed null, not as a kept variant.
3. **The continuation rule is the mechanism.** G0c (continuation rule only, uniform labelled set, no own-edge retries) equals G0 on every metric (nodes −0.28 [−1.44, +0.85], face changes +0.11 [−0.91, +1.26]) and beats U on all of them (+1.35 nodes [+0.19, +2.58], +1.28 face changes [+0.02, +2.57], node-curve AUC +0.66 [+0.01, +1.34]). G0l (graph labelled set with random continuation) loses the whole gain: vs G0 −1.35 nodes [−2.39, −0.33] and −0.94 face changes [−1.80, −0.17]; vs U nothing (+0.28 nodes, +0.22 face changes). So choosing *which labelled branch to continue from* (novelty of the reached node, its tipping ease, fixture proximity, settledness) is what produces both the coverage and the rare-event gain; choosing *which branches to label* with the graph kernel adds nothing measurable at K = 8.
4. Where the arms spend: G0, GS and G0c make more decisions in tippable states than U (361–373 of ~700 vs 338 of 708) and have far fewer short scenes (27–55 of ~140 vs 67 of 153 for U): the continuation rule keeps the object in states from which feasible, settled branches exist.

**Same-scene video** (pre-declared rule: first curriculum context of seed 11 in which GS reached ≥ 3 more distinct nodes than U, scene 0 → **C-1-i, seed 11, scene 0**; GS 13 nodes / 2 face changes vs U 6 / 0): `results/phase_2_13/videos/pairiter_C-1-i_s11_sc0.mp4`, panels U, G0, GS, G0c, synchronised by charged tick. A selected example, not a rate.

## Iteration confirmation (untouched seeds 31–33; FINAL, 297 of 297 sessions, analysed 2026-11-06 08:10 CET; `results/phase_2_13/summary_conf2.json`, figure `figures/conf2.png`)
Seeds 31–33 were never used for any design or tuning decision; U, G0 and G0c ran on all three seeds (81 pairs), GS on seeds 31–32 only (54 pairs; it had failed the round-1 rule, so its sessions are reported as a null check, not a kept variant). Same snapshot s3 and 300-s scene cap as round 1; **0 of 724 scenes wall-cut**; peak RSS per unit 0.74 GB.

| arm | sessions | charged ticks | executed branches | distinct nodes (mean) | transitions (mean) | tool-induced settled face changes (sessions with ≥ 1) | with fixture contact | decisions in tip-ease ≥ 1 states | short scenes |
|---|---|---|---|---|---|---|---|---|---|
| U | 81 | 348,000 | 5,347 | 12.09 | 8.7 | 287 (42/81) | 134 | 476/1015 | 86/211 |
| G0 | 81 | 348,000 | 5,252 | 13.06 | 9.17 | 389 (41/81) | 215 | 541/1019 | 35/186 |
| GS | 54 | 232,000 | 3,721 | 13.85 | 9.33 | 266 (26/54) | 143 | 333/678 | 6/115 |
| G0c | 81 | 348,000 | 5,365 | 13.77 | 9.89 | 470 (46/81) | 291 | 568/1036 | 76/212 |

| contrast | n pairs | Δ distinct nodes | Δ transitions | Δ node-curve AUC | Δ tool-induced face changes | wins / ties / losses | Δ fixture-assisted | Δ tip onsets |
|---|---|---|---|---|---|---|---|---|
| G0-U | 81 | +0.97 [+0.16, +1.78] | +0.47 [-0.21, +1.27] | +0.33 [-0.14, +0.81] | +1.26 [+0.20, +2.43] | 25/42/14 | +1.00 [+0.09, +2.05] | +1.56 [+0.26, +2.86] |
| G0c-U | 81 | +1.68 [+0.69, +2.59] | +1.19 [+0.37, +2.09] | +0.81 [+0.26, +1.30] | +2.26 [+0.89, +3.67] | 34/37/10 | +1.94 [+0.72, +3.19] | +2.69 [+1.14, +4.32] |
| G0c-G0 | 81 | +0.70 [-0.18, +1.51] | +0.72 [-0.01, +1.42] | +0.48 [-0.00, +0.99] | +1.00 [-0.37, +2.31] | 25/39/17 | +0.94 [-0.18, +2.04] | +1.14 [-0.46, +2.69] |
| GS-U | 54 | +1.83 [+0.72, +2.89] | +0.76 [-0.13, +1.69] | +1.02 [+0.41, +1.61] | +1.81 [+0.50, +3.17] | 19/23/12 | +1.20 [+0.00, +2.37] | +2.19 [+0.65, +3.83] |
| GS-G0 | 54 | +1.26 [+0.35, +2.09] | +0.67 [-0.07, +1.46] | +0.80 [+0.17, +1.45] | +0.89 [-0.32, +2.02] | 16/27/11 | +0.80 [-0.04, +1.65] | +1.19 [-0.32, +2.65] |

Per seed (mean paired difference over the 27 contexts):

| contrast | seed | n | Δ nodes | Δ face changes |
|---|---|---|---|---|
| G0 − U | 31 | 27 | +0.93 | +1.81 |
| G0 − U | 32 | 27 | +0.22 | +0.04 |
| G0 − U | 33 | 27 | +1.78 | +1.93 |
| G0c − U | 31 | 27 | +1.52 | +1.59 |
| G0c − U | 32 | 27 | +0.63 | +1.74 |
| G0c − U | 33 | 27 | +2.89 | +3.44 |

**Reading (the result of the iteration).**
1. **The continuation rule alone (G0c) is the best play policy of this series, and it replicates on untouched seeds on every metric**: vs uniform play +1.68 distinct nodes [+0.69, +2.59], +1.19 transitions [+0.37, +2.09], node-curve AUC +0.81 [+0.26, +1.30], +2.26 tool-induced settled face changes per session [+0.89, +3.67] (470 vs 287 in total, +64 %), +1.94 fixture-assisted [+0.72, +3.19], +2.69 tip onsets [+1.14, +4.32], and +1.14 decisions per session in tippable states; it is positive on every seed (face changes +1.59 / +1.74 / +3.44; nodes +1.52 / +0.63 / +2.89). It reaches 80 % of uniform play's final node count 183 ticks earlier on average [−388, +40].
2. **G0 (the full graph policy) also gains coverage on untouched seeds under the 300-s cap** (+0.98 nodes [+0.16, +1.78]; face changes +1.26 [+0.20, +2.43]), which it did not in the frozen runs (+0.30 nodes with the 150-s cap). Together with 0 wall cuts here versus 5–13 % there, the frozen-run coverage null is most plausibly the load confound: a cut scene restarts from a fresh pose and breaks the chain the continuation rule builds. G0 is weaker than G0c (G0c − G0 +0.70 nodes [−0.19, +1.51], +1.00 face changes [−0.37, +2.31]; pooled over all 135 pairs +0.64 face changes [−0.28, +1.58], fixture-assisted +0.76 [+0.02, +1.52]) and inconsistent across seeds (seed 32: +0.04 face changes), so the graph-kernel labelled set and own-edge retries are at best neutral and may cost: they spend labelled slots on predicted-novel branches instead of random ones.
3. **GS is inconsistent across seed sets**: on development seeds it equalled G0 (nodes −0.09) and failed the rule; on the untouched seeds it beats G0 on nodes (+1.26 [+0.35, +2.09], 54 pairs) and equals it on face changes (+0.89 [−0.32, +2.02]). Pooled over 108 pairs GS − G0 is +0.58 nodes [−0.11, +1.26] and +0.09 face changes. The atlas's proposals may add coverage, but the evidence is not stable enough to keep GS; a decisive test needs a further untouched seed set.

### Pooled over every seed set run under identical conditions (round 1 + confirmation; post hoc, for precision only)
| contrast | n pairs (seeds) | Δ distinct nodes | Δ tool-induced face changes | wins / ties / losses | Δ fixture-assisted | totals |
|---|---|---|---|---|---|---|
| G0c-U | 135 (11, 12, 31, 32, 33) | +1.55 [+0.82, +2.30] | +1.87 [+0.93, +2.88] | 52/62/21 | +1.61 [+0.73, +2.47] | 768 vs 516 face changes; 1852 vs 1643 nodes |
| G0-U | 135 (11, 12, 31, 32, 33) | +1.24 [+0.61, +1.88] | +1.22 [+0.44, +2.05] | 46/63/26 | +0.85 [+0.23, +1.51] | 681 vs 516 face changes; 1810 vs 1643 nodes |
| G0c-G0 | 135 (11, 12, 31, 32, 33) | +0.31 [-0.40, +0.98] | +0.64 [-0.28, +1.58] | 41/60/34 | +0.76 [+0.02, +1.52] | 768 vs 681 face changes; 1852 vs 1810 nodes |
| GS-U | 108 (11, 12, 31, 32) | +1.69 [+0.89, +2.48] | +1.14 [+0.14, +2.19] | 36/46/26 | +1.06 [+0.32, +1.89] | 520 vs 397 face changes; 1495 vs 1313 nodes |
| GS-G0 | 108 (11, 12, 31, 32) | +0.58 [-0.11, +1.26] | +0.09 [-0.87, +1.07] | 29/51/28 | +0.55 [-0.07, +1.24] | 520 vs 510 face changes; 1495 vs 1432 nodes |

**Same-scene video** (rule declared before looking at the confirmation sessions: first curriculum context of seed 31 in which G0c had ≥ 2 more tool-induced face changes than U in that session, scene 0 → **B-1-i, seed 31, scene 0**; G0c 5 vs U 3 face changes, 16 vs 14 nodes in the session): `results/phase_2_13/videos/pairconf2_B-1-i_s31_sc0.mp4`, panels U, G0, GS, G0c synchronised by charged tick. A selected example, not a rate.

## Verdict of the iteration (written 2026-11-06 08:10 CET, after every result was seen)
The question of the user's request — "transferable graphs improve exploration or planning" — now has a sharper answer than at the phase close. **Exploration: yes, through one mechanism, and it is not the graph's transfer or its labelled-set ranking but the state-aware choice of which labelled branch to continue from** (novelty of the reached node, its geometric tipping ease, fixture proximity, settledness; ε = 0.2 random). That rule alone, on top of uniform proposals and a uniform labelled set, raises distinct reached states by about 14 % and tool-induced support-face changes by about 64 % at identical charged simulator ticks on untouched seeds (81 pairs, every interval excluding 0), and it does so on every seed. The graph-kernel labelled set, own-edge retries, mapped source edges (G1), and atlas proposals (GS) add nothing reliable on top of it. **Planning: no**; the start-state stratification shows the face-change benchmark is physically capped (0 of 25 from flat starts for every controller), and the graph can only re-rank what the primitives can do. **Transfer: a small early-coverage effect only** (+0.33 nodes at 10 % of the budget), gone by half the budget. The earlier coverage null for G0 (Phase 2.13 pre-registered result) is most plausibly the 150-s scene-cap load confound and is superseded by these matched runs for the coverage claim; the pre-registered face-change result stands.

## Decisions
- 05:33 (DECISIONS 14): run round 1 as above; GS confirmation only under the stated rule; the ablations are informative either way.
- 06:30 (DECISIONS 15): with 203 of 270 round-1 sessions in and the rule met, the iteration confirmation was started on untouched seed 31 immediately (U, G0, GS, G0c; root `results/phase_2_13/conf2`, tag c2, same snapshot s3 and 300-s cap, 4 units so that round 1 is not slowed), seed 32 to follow when round 1 finishes. G0c is included because, if it replicates, the simplest mechanism (continuation rule only) is the one to carry forward. The rule will be re-checked on the full round-1 data; if it fails there, the GS confirmation is reported as not kept.

- 06:57: a third untouched seed (33) was added for U, G0 and G0c only (3 more units; 81 pairs for the contrasts that matter, GS stays at 54), declared before any confirmation session had been looked at.

Resume of the confirmation (seeds 31–32: U G0 GS G0c; seed 33: U G0 G0c): `python scripts/v213/jobs213.py play --seeds 31 32 --arms U G0 GS G0c --root results/phase_2_13/conf2 --snap s3 --tag c2 --scene-limit 300 && cp jobs/p213_play.txt jobs/p213_conf2.txt && scripts/guard/launch.sh q213_conf2 1G -- python scripts/guard/queue.py jobs/p213_conf2.txt --parallel 11 --global-prefix p213_c2 --min-free-gb 8` and the same with `--seeds 33 --arms U G0 G0c` (file `jobs/p213_conf2c.txt`); analysis `python scripts/v213/analyze213.py --root results/phase_2_13/conf2 --arms U G0 GS G0c --seeds 31 32 33 --out results/phase_2_13/summary_conf2.json`.
- 06:55 (DECISIONS 16): on the full round-1 data GS fails the rule (−0.70 face changes vs G0) → **not kept**; **G0c is the variant carried forward** (simplest mechanism, equal to G0); the running confirmation on seeds 31–32 keeps all four arms (U, G0, GS, G0c) because the GS units were already running and a confirmed null is cheap. The confirmation's question is now: does the coverage gain of the continuation rule (G0 / G0c vs U) replicate on untouched seeds under the 300-s cap?
- 08:06 (DECISIONS 17): confirmation final; **G0c (continuation rule only) is the kept play policy of the series**; G0's coverage null in the frozen runs is attributed to the scene-cap confound (matched evidence, not a re-analysis of the frozen records); GS not kept (inconsistent across seed sets).
