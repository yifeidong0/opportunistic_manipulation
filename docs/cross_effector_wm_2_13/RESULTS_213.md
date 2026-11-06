# Phase 2.13 results — transferable contact-transition graphs

Updated 2026-11-06 08:10 CET. **Status: COMPLETE — pre-registered result (02:29) plus the post-hoc iteration (round 1 and untouched-seed confirmation, final 08:06; updated 2026-11-06 08:10 CET).** Built by `scripts/v213/page213.py` from `results/phase_2_13/summary.json` (commit 6a5065d); design frozen 2026-11-05 22:10 CET (`DESIGN_213.json`, sha 4ee16605c2b3). Simulation only (ManiSkill 3 CPU PhysX, xArm7 holding a rigid everyday object as the tool). Phase 2.10b/2.12 numbers are context, never matched evidence.

## What is being tested (four lines)
1. Phase 2.12 found that transferred contact rankings are real but are spent in states that cannot tip: tipping is a property of the *state*. 2. Phase 2.13 builds, during goal-free play, a directed contact-transition graph (nodes = canonical gravity cell × fixture relation of the object configuration, edges = executed branches with their realised contact trace) and uses it to choose which branches to label and **which state to continue from** (G0), and to map frozen edges from earlier tool/object/fixture contexts (G1). 3. Controls at identical charged simulator ticks on identical scenes: uniform play (U), the frozen state-blind atlas of 2.12 (S) and shuffled sources (G1s). 4. 27 contexts = 3 tools × 3 objects × 3 fixtures in a frozen curriculum; anchor 12,000 ticks, every other context 4,000; seeds 1–2.

## Verdict
**H1 (reachability-aware exploration): partly supported, for rare events only.** At equal charged simulator ticks on identical scenes, graph-frontier play (G0: own-graph node novelty, tipping ease and fixture terms for the labelled set and for the state to continue from) produced more tool-induced settled support-face changes than uniform play: pre-registered seeds 1–3, 81 pairs, +0.84 per 4,000–12,000-tick session [−0.24, +1.95]; independent replication on untouched seeds 21–22, 54 pairs, +1.28 [+0.04, +2.80]; pooled (post hoc) 134 pairs +1.02 [+0.19, +1.90], totals 491 vs 354 (+39 %), fixture-assisted +0.87 [+0.31, +1.49]. It did **not** increase distinct reached states or transitions (+0.30 nodes [−0.32, +0.91]); the state-blind frozen atlas S reached the most distinct nodes (+1.82 [+0.93, +2.74] vs U) without more face changes. The oracle probes show the mechanism: G0 spends its decisions in states with far higher tipping ease (top tercile mean 8.5 vs 1.8 for U), where a tipping candidate exists in 50 % of probed states. **H2 (structured transfer): not supported.** Mapped source edges added nothing over the own graph (G1 − G0 −0.42 face changes [−1.47, +0.61]; 659 mapped edges executed, 3.6 % face changes against 3.3 % for all branches) and the shuffled-source control was indistinguishable (G1 − G1s −0.04 [−0.83, +0.70]); the development variant with more face-change sources (G2) was worse than G0 on fresh seeds (−1.04 [−2.32, +0.21]). **H3 (graph-informed MPC): not supported at this sample.** With the same world model, scored count and trials, M1 − M0 +4.4 points [−2.7, +11.4] over 114 valid pairs and +1.9 [−5.7, +9.4] on the 53 support-face goals; shuffled sources and the trust variant equal M0 on the face strata. **H4 (downstream world model): not supported.** Two identical 600-step fine-tunes of the Phase 2.10 world model on U play versus G1 play (equal charged budgets), evaluated free-running on 1,895 held-out rollouts from the seed-3 sessions of every arm: combined error at 30 ticks 0.862 (WM_U) vs 0.884 (WM_G) vs 0.874 (no fine-tune), on the 121 tipped rollouts 2.103 vs 2.083 vs 2.036, on the 37 tipped rollouts at 60 ticks 2.764 vs 2.652 vs 2.837; tip-onset detection 0.857 vs 0.881 vs 0.852 (n = 210). Differences are within 1–3 % and inconsistent in sign; the graph-guided play data do not give a better model on this panel. **H5 (generalisation limits):** the geometry descriptor distance to the nearest source did not predict mapped-edge success (78 G1 sessions with ≥ 3 executed mapped edges: Spearman 0.05, p = 0.65 for the same-mode rate; same-mode 0.41 / 0.38 / 0.38 and execution 0.50 / 0.51 / 0.48 in the near / middle / far distance bins), so retrieval confidence cannot be read off these descriptors; the 8/8/8 and 4/4/4 category study was declared but not run. **Physical bottleneck, not policy:** a tool-induced face change starts from a flat rest in 0.3 % of branches (32 of 10,241; almost only the wood block via rotation-following arcs) but from standing / edge states in 30–60 %, and continuing into a state with tipping ease ≥ 2 makes a face change at the next decision 70–100 % likely; the graph policy exploits that chaining, which is why it yields more rare events without more coverage. Compared with Phase 2.12 (state-blind targeting, no rare-event gain), the state-aware policy is the first play rule in this series to raise rare-event yield at matched budget; the transfer of contacts across tools / objects / fixtures still shows no benefit in any form tested (atlas, mapped edges, graph proposals for MPC).

_Verdict written 2026-11-06 02:30 CET (written after every result of the phase was seen) after the data were seen; the tables below are regenerated from the records._

**Hypotheses.** H1 reachability-aware exploration (G0 vs U, S): more distinct reached states / transitions and more tool-induced settled face changes per charged tick. H2 structured transfer (G1 vs G0 and vs G1s on transferred contexts). H3 graph-informed MPC and H4 downstream world model: NOT RUN in this phase (gates g2/g3; see Decisions) — no claim is made. H5 generalisation limits: descriptive only (3 × 3 × 3 training-family contexts, no 8/8/8 or 4/4/4 run; declared factor sets in DESIGN_213.json `E4_FACTORS`).

## Contexts, arms, budgets
Tools A `ycb:040_large_marker`, B `ycb:011_banana`, C `ycb:004_sugar_box`; objects 1 `036_wood_block` (9 × 9 × 21 cm), 2 `003_cracker_box` (7 × 16 × 22 cm), 3 `Wrigley_Orbit_Mint_Variety_18_Count` (5 × 19 × 23 cm); fixtures i straight wall `cd821597ad68fa97` (gap 2.1 cm, height 0.98 H), ii low step `7ec53cb8ed37b0f8` (gap 0.3 cm, height 0.22 H), iii turned wall `bff6c3b3207a7537` (30°, gap 1.0 cm). Curriculum: A-1-i → B-1-i → C-1-i → A-2-i → A-3-i → A-1-ii → A-1-iii → A-2-ii → A-3-ii → B-2-i → A-2-iii → C-2-i → C-3-i → B-3-i → A-3-iii → B-1-ii → B-2-ii → B-3-ii → B-3-iii → B-2-iii → B-1-iii → C-2-ii → C-3-ii → C-1-ii → C-2-iii → C-3-iii → C-1-iii.
Arms: **U** uniform feasible play (Phase 2.10b arm A, unchanged): random labelled set of K = 8 of up to 30 IK-feasible proposals, continue from a random settled branch; **S** state-blind frozen contact atlas (Phase 2.12 Ez: 2.10b arm E with the atlas frozen): atlas top-2 per target mode first in the pool, labelled set 2 random + 2 disagreement + 2 atlas + novelty, continue from the rarest effect bin; **G0** graph-frontier play, no source graph: own graph only; labelled set 3 uniform + 2 frontier (predicted new node, kernel over own edges from the same cell) + 2 bridge (predicted gain in tipping ease / fixture approach) + 1 retry of a rare own edge; continue from the branch end with the highest frontier value; **G1** G0 + frozen mapped source graphs: at context k the graphs of this arm's finished contexts < k (similarity-weighted), mapped by canonical object axes; 1-2 mapped edges per decision first in the pool and one labelled slot; the sources are never updated by destination outcomes within a context; **G1s** G1 with the source graphs' source cells shuffled across their edges (same edges, wrong states): transfer-specific negative control.
Charged ticks = every labelled branch (its control ticks + settling), counterfactual branches included; identical per arm and context. Scenes (start pose, fixture placement) are drawn from arm-independent seeds, so every arm meets the same scenes.
Graph bins: cube-map cell of the canonical body-frame gravity direction, component threshold 0.4 (faces, edges, corners); gap bins touch < 5 mm, near < 4 cm, far; yaw object longest axis vs fixture face, folded to [0, 45] deg, 15 deg bins; node key = cell | gap bin | yaw bin; tipping ease = COM height / min distance from COM projection to a support edge (geometry only). Labels per edge: multi-label per executed branch: contact (tool touched), env (fixture touched), tip_onset (peak tilt >= 25 deg), face_change (settled tilt >= 25 deg), mode = atlas210b.mode_of (tip > fixture > pivot > slide > none; no contact); tool-induced settled face change = face_change and contact.

## Videos
Every simulator image is a kinematic replay of logged states (joint positions and object pose per tick, forces from the logged simulated impulses); nothing is re-simulated or staged. Clip rules were fixed in `DESIGN_213.json` (videos) before any outcome.

| file | content | status | duration s | frames | codec | sha256 (16) | source records |
|---|---|---|---|---|---|---|---|
| `bridge_s1.mp4` |  | complete | 26.7 | 801 | h264 | 052e4f4314313506 | A-2-i |
| `hero_G1_s1.mp4` | 0.6x | complete | 366.6 | 10997 | h264 | 3c24c75cc392b35f | G1 s1 |
| `hero_long_G1_s1.mp4` | 0.6x | complete | 697.7 | 20930 | h264 | c31f195b230faedf | G1 s1 |
| `microscope_G1_s1_A-1-i.mp4` | stratified deterministic sample (seed 213): face changes, fixture, pivot, slide, none, then any | complete | 191.0 | 5731 | h264 | 6cb6e32774070c9d | A-1-i |
| `pair_A-1-i_s1_sc0.mp4` | identical scene for every arm; every labelled branch replayed in charged order, counterfactual branches included | complete | 77.2 | 1544 | h264 | 4b050aa9fbfc920b | A-1-i |
| `pair_A-3-i_s1_sc0.mp4` | identical scene for every arm; every labelled branch replayed in charged order, counterfactual branches included | complete | 91.7 | 1833 | h264 | b6dfc477e760a45e | A-3-i |
| `pair_B-1-ii_s1_sc0.mp4` | identical scene for every arm; every labelled branch replayed in charged order, counterfactual branches included | complete | 73.6 | 1472 | h264 | 105a1ba22f465599 | B-1-ii |
| `pairconf2_B-1-i_s31_sc0.mp4` | identical scene for every arm; every labelled branch replayed in charged order, counterfactual branches included | complete | 91.2 | 1824 | h264 | 667b8a37aabe7359 | B-1-i |
| `pairconf_C-1-i_s21_sc0.mp4` | identical scene for every arm; every labelled branch replayed in charged order, counterfactual branches included | complete | 81.8 | 1637 | h264 | b201d9bd522d08fa | C-1-i |
| `pairiter_C-1-i_s11_sc0.mp4` | identical scene for every arm; every labelled branch replayed in charged order, counterfactual branches included | complete | 104.0 | 2080 | h264 | e34ec12b19924361 | C-1-i |

## Play: coverage and rare events (all complete sessions)
| arm | sessions (complete / partial) | charged ticks | executed branches | distinct nodes (mean / session) | distinct transitions (mean) | nodes per 1k ticks | AUC nodes | tool-induced settled face changes (sessions with ≥ 1) | … with fixture contact | passive face changes | tip onsets | decisions in tip-ease ≥ 1 states | ticks > 45 N per 1k | peak RSS MB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| U · uniform play (Phase 2.10b arm A) | 81 / 0 | 348,000 | 5,422 | 11.98 | 8.35 | 2.825 | 7.653 | 190 (38/81) | 89 (22) | 37 | 297 | 479/1058 | 238.1 | 684 |
| S · frozen state-blind contact atlas (Phase 2.12 Ez) | 81 / 0 | 348,000 | 5,839 | 13.79 | 9.11 | 3.266 | 8.494 | 171 (38/81) | 90 (25) | 44 | 280 | 456/1057 | 208.3 | 747 |
| G0 · graph-frontier play, no source | 81 / 0 | 348,000 | 5,400 | 12.32 | 8.36 | 2.918 | 7.544 | 258 (35/81) | 140 (25) | 50 | 366 | 496/1039 | 237.3 | 682 |
| G1 · graph-frontier play + mapped frozen sources | 81 / 0 | 348,000 | 5,415 | 12.05 | 8.17 | 2.842 | 7.545 | 224 (33/81) | 111 (21) | 39 | 323 | 485/1010 | 232.0 | 683 |
| G1s · same with shuffled sources (control) | 81 / 0 | 348,000 | 5,400 | 12.07 | 8.79 | 2.852 | 7.293 | 227 (36/81) | 114 (25) | 55 | 332 | 468/1020 | 231.3 | 701 |

Anchor determinism (G0, G1, G1s share the code path without a source on A-1-i; must coincide): {"1": {"edges": [225, 225, 225], "nodes": [30, 30, 30], "tool_tips": [1, 1, 1], "identical": true}, "2": {"edges": [187, 187, 187], "nodes": [27, 27, 27], "tool_tips": [8, 8, 8], "identical": true}, "3": {"edges": [191, 191, 191], "nodes": [22, 26, 24], "tool_tips": [0, 1, 0], "identical": false}}.

**Scene wall-clock limit (load confound).** Every play scene inherits the Phase 2.10b 150-s wall-clock cap; under 15–25 parallel units some scenes stopped before their 6 decisions. Per arm (all seeds): U: 16 of 219 scenes cut by the wall limit, 106 with fewer than 6 decisions for any reason, mean scene wall 97.1 s; S: 24 of 183 scenes cut by the wall limit, 34 with fewer than 6 decisions for any reason, mean scene wall 131.1 s; G0: 12 of 189 scenes cut by the wall limit, 44 with fewer than 6 decisions for any reason, mean scene wall 109.3 s; G1: 13 of 173 scenes cut by the wall limit, 23 with fewer than 6 decisions for any reason, mean scene wall 119.2 s; G1s: 11 of 175 scenes cut by the wall limit, 22 with fewer than 6 decisions for any reason, mean scene wall 120.3 s. Charged ticks are unaffected (budgets are met by more scenes), but a cut scene means a fresh start pose, which is why the seed-3 anchors of G0 / G1 / G1s diverged (identical edges counts, different continuations after a cut).

![coverage](../../results/phase_2_13/figures/coverage.png)

### Paired contrasts (cluster bootstrap over (context, seed), 2,000 resamples, 95 % intervals)
| contrast (paired by context × seed) | n pairs | Δ distinct nodes | Δ distinct transitions | Δ AUC nodes | Δ tool-induced face changes | Δ fixture-assisted | Δ tippable decisions | wins / ties / losses (nodes) | transferred contexts only: Δ nodes | Δ face changes |
|---|---|---|---|---|---|---|---|---|---|---|
| G0-U | 81 | +0.35 [-0.43, +1.09] (n=81) | +0.01 [-0.83, +0.85] (n=81) | -0.11 [-0.56, +0.35] (n=81) | +0.84 [-0.23, +1.95] (n=81) | +0.63 [-0.09, +1.42] (n=81) | +0.21 [-0.35, +0.77] (n=81) | 39/9/33 | +0.40 [-0.39, +1.13] (n=78) | +0.94 [-0.17, +2.08] (n=78) |
| G1-U | 81 | +0.07 [-0.78, +0.93] (n=81) | -0.17 [-1.02, +0.74] (n=81) | -0.11 [-0.56, +0.38] (n=81) | +0.42 [-0.63, +1.47] (n=81) | +0.27 [-0.52, +1.10] (n=81) | +0.07 [-0.51, +0.63] (n=81) | 30/15/36 | +0.06 [-0.81, +0.94] (n=78) | +0.49 [-0.62, +1.60] (n=78) |
| S-U | 81 | +1.81 [+0.93, +2.74] (n=81) | +0.77 [-0.10, +1.58] (n=81) | +0.84 [+0.34, +1.34] (n=81) | -0.23 [-1.02, +0.51] (n=81) | +0.01 [-0.54, +0.58] (n=81) | -0.28 [-0.81, +0.27] (n=81) | 47/13/21 | +1.81 [+0.85, +2.74] (n=78) | -0.22 [-1.00, +0.51] (n=78) |
| G1-G0 | 81 | -0.27 [-1.05, +0.49] (n=81) | -0.18 [-0.91, +0.54] (n=81) | +0.00 [-0.41, +0.43] (n=81) | -0.42 [-1.47, +0.60] (n=81) | -0.36 [-1.20, +0.42] (n=81) | -0.14 [-0.53, +0.25] (n=81) | 34/15/32 | -0.33 [-1.10, +0.49] (n=78) | -0.45 [-1.54, +0.67] (n=78) |
| G1-G1s | 81 | -0.03 [-0.79, +0.78] (n=81) | -0.62 [-1.43, +0.18] (n=81) | +0.25 [-0.20, +0.72] (n=81) | -0.04 [-0.83, +0.70] (n=81) | -0.04 [-0.78, +0.70] (n=81) | +0.21 [-0.16, +0.56] (n=81) | 33/19/29 | -0.05 [-0.89, +0.77] (n=78) | -0.05 [-0.83, +0.70] (n=78) |
| G1s-G0 | 81 | -0.25 [-1.05, +0.59] (n=81) | +0.43 [-0.37, +1.24] (n=81) | -0.25 [-0.71, +0.22] (n=81) | -0.38 [-1.41, +0.63] (n=81) | -0.32 [-1.06, +0.43] (n=81) | -0.35 [-0.75, +0.05] (n=81) | 31/17/33 | -0.28 [-1.09, +0.59] (n=78) | -0.40 [-1.45, +0.67] (n=78) |
| G1s-U | 81 | +0.10 [-0.75, +0.94] (n=81) | +0.44 [-0.47, +1.31] (n=81) | -0.36 [-0.79, +0.08] (n=81) | +0.46 [-0.46, +1.43] (n=81) | +0.31 [-0.37, +1.06] (n=81) | -0.14 [-0.74, +0.47] (n=81) | 38/6/37 | +0.12 [-0.73, +1.01] (n=78) | +0.54 [-0.39, +1.54] (n=78) |

### By factor axis (first-step contexts and the anchor)
| contexts | arm | n | distinct nodes | transitions | tool-induced face changes | fixture-assisted |
|---|---|---|---|---|---|---|
| tool | U | 6 | 10.67 | 6.5 | 0.17 | 0.17 |
| tool | S | 6 | 12.83 | 7.17 | 0.17 | 0.17 |
| tool | G0 | 6 | 11.5 | 6.67 | 0.0 | 0.0 |
| tool | G1 | 6 | 12.33 | 7.33 | 2.17 | 1.17 |
| tool | G1s | 6 | 9.33 | 6.67 | 0.0 | 0.0 |
| object | U | 6 | 13.0 | 8.33 | 2.67 | 0.17 |
| object | S | 6 | 15.17 | 9.5 | 2.5 | 1.33 |
| object | G0 | 6 | 13.17 | 9.0 | 1.67 | 1.0 |
| object | G1 | 6 | 11.67 | 7.83 | 1.67 | 0.17 |
| object | G1s | 6 | 12.17 | 8.83 | 1.5 | 0.33 |
| fixture | U | 6 | 11.5 | 6.83 | 1.33 | 0.83 |
| fixture | S | 6 | 16.0 | 10.83 | 1.67 | 0.5 |
| fixture | G0 | 6 | 12.5 | 7.33 | 1.17 | 0.17 |
| fixture | G1 | 6 | 14.83 | 8.67 | 1.83 | 0.83 |
| fixture | G1s | 6 | 15.67 | 11.5 | 4.0 | 3.33 |
| anchor | U | 3 | 27.33 | 17.0 | 4.67 | 3.33 |
| anchor | S | 3 | 29.33 | 17.67 | 4.0 | 2.0 |
| anchor | G0 | 3 | 26.33 | 16.0 | 3.0 | 2.0 |
| anchor | G1 | 3 | 27.67 | 17.0 | 3.33 | 2.0 |
| anchor | G1s | 3 | 27.0 | 16.67 | 3.0 | 2.0 |
| later | U | 60 | 11.28 | 8.25 | 2.52 | 1.2 |
| later | S | 60 | 12.75 | 8.67 | 2.22 | 1.2 |
| later | G0 | 60 | 11.6 | 8.18 | 3.87 | 2.12 |
| later | G1 | 60 | 11.0 | 7.8 | 3.0 | 1.53 |
| later | G1s | 60 | 11.23 | 8.33 | 3.08 | 1.43 |

![tips](../../results/phase_2_13/figures/tips.png)

## Method iteration (development, then confirmation on untouched seeds)
After the pre-registered arms were seen (23:35), the logs were mined for what predicts a tool-induced face change (DECISIONS 8): from a flat rest 0.3 % of branches, from standing / edge states 30–60 %, and a continuation into a state with tipping ease ≥ 2 makes a face change at the next decision 70–100 % likely. **G2** (tip-targeted graph play: labelled set by the library's P(face change | aligned cell, family) and a tipping-ease prior, continuation by the predicted face-change chance of the reached state, 4 mapped face-change edges) and **G2n** (G2 without sources) were run on development seeds 11–12 over the anchor and the six first-step contexts against U; the kept variants were then run on untouched seeds 21–22 over all 27 contexts against U and G0. These are post-hoc iterations and are labelled as such; the pre-registered result above is unchanged.

### Development trial (seeds 11–12, 7 contexts; used for the keep decision)
Rule (DECISIONS 8): keep a variant if it beats U on tool-induced face changes or on distinct transitions on these seeds; both G2 and G2n were sent to confirmation.

| arm | sessions | charged ticks | executed branches | distinct nodes (mean) | transitions (mean) | tool-induced settled face changes (sessions with ≥ 1) | with fixture contact | decisions in tip-ease ≥ 1 states | mapped edges executed (face changes) |
|---|---|---|---|---|---|---|---|---|---|
| U | 14 | 72,000 | 1,193 | 13.5 | 8.5 | 20 (6/14) | 14 | 164/209 | 0 (0) |
| G2 | 14 | 72,000 | 1,152 | 14.29 | 9.64 | 34 (4/14) | 27 | 156/197 | 122 (2) |
| G2n | 14 | 72,000 | 1,186 | 15.57 | 10.14 | 36 (5/14) | 30 | 168/209 | 0 (0) |

| contrast | n pairs | Δ tool-induced face changes | wins / ties / losses | Δ fixture-assisted | Δ distinct nodes | Δ transitions |
|---|---|---|---|---|---|---|
| G2-U | 14 | +1.00 [-0.36, +2.71] (n=14) | 3/7/4 | +0.93 [-0.07, +2.36] (n=14) | +0.79 [-0.93, +2.50] (n=14) | +1.14 [+0.07, +2.36] (n=14) |
| G2n-U | 14 | +1.14 [-0.21, +2.93] (n=14) | 5/6/3 | +1.14 [-0.07, +2.71] (n=14) | +2.07 [+0.50, +4.00] (n=14) | +1.64 [+0.43, +3.07] (n=14) |
| G2-G2n | 14 | -0.14 [-1.57, +1.29] (n=14) | 2/10/2 | -0.21 [-1.29, +0.64] (n=14) | -1.29 [-3.86, +0.79] (n=14) | -0.50 [-1.93, +0.79] (n=14) |

### Confirmation (untouched seeds 21–22, all 27 contexts)
Seeds never used for any design or tuning decision; U and G0 re-run on the same seeds for a matched comparison.

| arm | sessions | charged ticks | executed branches | distinct nodes (mean) | transitions (mean) | tool-induced settled face changes (sessions with ≥ 1) | with fixture contact | decisions in tip-ease ≥ 1 states | mapped edges executed (face changes) |
|---|---|---|---|---|---|---|---|---|---|
| U | 54 | 232,000 | 3,598 | 11.98 | 8.24 | 164 (24/54) | 40 | 310/690 | 0 (0) |
| G0 | 54 | 232,000 | 3,625 | 12.17 | 8.87 | 233 (26/54) | 106 | 300/680 | 0 (0) |
| G2n | 54 | 232,000 | 3,596 | 12.35 | 7.85 | 206 (24/54) | 70 | 304/663 | 0 (0) |
| G2 | 54 | 232,000 | 3,594 | 12.09 | 8.26 | 178 (18/54) | 101 | 306/660 | 568 (17) |

| contrast | n pairs | Δ tool-induced face changes | wins / ties / losses | Δ fixture-assisted | Δ distinct nodes | Δ transitions |
|---|---|---|---|---|---|---|
| G0-U | 54 | +1.28 [+0.04, +2.80] (n=54) | 19/25/10 | +1.22 [+0.37, +2.20] (n=54) | +0.18 [-0.93, +1.31] (n=54) | +0.63 [-0.35, +1.69] (n=54) |
| G2-U | 54 | +0.26 [-0.87, +1.44] (n=54) | 11/30/13 | +1.13 [+0.37, +2.00] (n=54) | +0.11 [-0.96, +1.17] (n=54) | +0.02 [-0.78, +0.89] (n=54) |
| G2n-U | 54 | +0.78 [-0.54, +2.20] (n=54) | 16/27/11 | +0.56 [-0.11, +1.44] (n=54) | +0.37 [-0.63, +1.37] (n=54) | -0.39 [-1.22, +0.43] (n=54) |
| G2-G2n | 54 | -0.52 [-1.61, +0.59] (n=54) | 8/30/16 | +0.57 [-0.28, +1.54] (n=54) | -0.26 [-1.06, +0.56] (n=54) | +0.41 [-0.35, +1.22] (n=54) |
| G2-G0 | 54 | -1.02 [-2.24, +0.22] (n=54) | 8/28/18 | -0.09 [-1.07, +0.87] (n=54) | -0.07 [-1.07, +1.02] (n=54) | -0.61 [-1.57, +0.46] (n=54) |


![dev](../../results/phase_2_13/figures/dev.png)
![conf](../../results/phase_2_13/figures/conf.png)

### Pooled estimate over every seed in which G0 and U ran unchanged (post hoc, not pre-registered)
| contrast | n pairs (seeds) | Δ tool-induced face changes / session | wins / ties / losses | Δ fixture-assisted | Δ distinct nodes | Δ transitions | totals |
|---|---|---|---|---|---|---|---|
| G0-U | 135 (1, 2, 21, 22, 3) | +1.01 [+0.18, +1.88] (n=135) | 38/71/26 | +0.87 [+0.30, +1.49] (n=135) | +0.28 [-0.35, +0.90] (n=135) | +0.26 [-0.40, +0.92] (n=135) | {'G0': 491, 'U': 354} |
| G2-U | 54 (21, 22) | +0.26 [-0.87, +1.48] (n=54) | 11/30/13 | +1.13 [+0.39, +2.02] (n=54) | +0.11 [-0.93, +1.17] (n=54) | +0.02 [-0.81, +0.91] (n=54) | {'G2': 178, 'U': 164} |
| G2n-U | 54 (21, 22) | +0.78 [-0.54, +2.24] (n=54) | 16/27/11 | +0.56 [-0.11, +1.44] (n=54) | +0.37 [-0.61, +1.43] (n=54) | -0.39 [-1.22, +0.44] (n=54) | {'G2n': 206, 'U': 164} |
| G2-G0 | 54 (21, 22) | -1.02 [-2.26, +0.18] (n=54) | 8/28/18 | -0.09 [-1.11, +0.91] (n=54) | -0.07 [-1.09, +1.00] (n=54) | -0.61 [-1.57, +0.44] (n=54) | {'G2': 178, 'G0': 233} |
| G2n-G0 | 54 (21, 22) | -0.50 [-1.56, +0.48] (n=54) | 9/32/13 | -0.67 [-1.37, -0.02] (n=54) | +0.18 [-0.65, +0.96] (n=54) | -1.02 [-1.85, -0.28] (n=54) | {'G2n': 206, 'G0': 233} |

*Seeds 1–3 are the pre-registered test (the primary evidence); seeds 21–22 were run as matched controls for the development variants with the G0 and U code unchanged, so they are an independent replication; the pooled line combines both and was computed after both were seen. Development seeds 11–12 are excluded.*

## Post-hoc iteration round (2026-11-06, after the phase closed; ITERATION_213.md)
### Graph-MPC by the measured start state (existing trials, no new runs)
The start node of every MPC trial was computed from the first logged object pose with the play graphs' binning. **No controller changes a support face from a flat start (0 of 25 for all four)**: the play graphs hold almost no verified flat-to-standing edges (0.3 % of branches), so graph candidates cannot exist there; from tippable starts the baseline already succeeds in 18 % and the graph adds one trial. The planning question is bounded by the primitive set's physical capability, not by proposal ranking.

| stratum · start state | n pairs | M0 baseline | M1 graph-MPC | M1 − M0 (95 % CI) | M2 shuffled | M3 trust |
|---|---|---|---|---|---|---|
| support-face goals · flat start (tip ease < 1) | 25 | 0/25 | 0/25 | +0.00 [+0.00, +0.00] (n=25) | 0/25 | 0/25 |
| support-face goals · tippable start (≥ 1) | 28 | 5/28 | 6/28 | +0.04 [-0.11, +0.21] (n=28) | 5/28 | 5/28 |
| all goals · flat | 57 | 19/57 | 22/57 | +0.05 [-0.05, +0.16] (n=57) | 0/25 | 0/25 |
| all goals · tippable | 57 | 21/57 | 23/57 | +0.04 [-0.07, +0.14] (n=57) | 5/28 | 5/28 |
| yaw goals | 44 | 24/44 | 26/44 | +0.05 [-0.09, +0.18] (n=44) | — | — |
| reposition | 17 | 11/17 | 13/17 | +0.12 [-0.18, +0.41] (n=17) | — | — |
| repose | 43 | 6/43 | 5/43 | -0.02 [-0.12, +0.07] (n=43) | 0/26 | 0/26 |

### Cold-start transfer (existing play records)
In a new context the own graph is empty, so mapped source edges can only matter early. Mapped edges (G1) give a small early coverage advantage over the own graph and over the shuffled control (about a third of a node at 10–20 % of the budget) that vanishes by half the budget; they do not bring the first face change earlier. The state-blind atlas's early advantage is twice as large and also fades. G0 reaches its *first* face change later than U while producing more in total: it chains into standing states rather than hitting them early.

| contrast (78 pairs, non-anchor contexts, seeds 1–3) | Δ nodes @5 % of budget | @10 % | @20 % | @50 % | Δ ticks to first face change (censored) | sessions with a face change |
|---|---|---|---|---|---|---|
| G1-G0 | +0.00 [-0.27, +0.27] (n=78) | +0.33 [+0.08, +0.59] (n=78) | +0.28 [-0.05, +0.61] (n=78) | +0.08 [-0.44, +0.59] (n=78) | +124.19 [-106.48, +356.84] (n=78) | 0.385 vs 0.423 |
| G1-G1s | +0.06 [-0.14, +0.28] (n=78) | +0.27 [+0.00, +0.55] (n=78) | +0.40 [+0.06, +0.74] (n=78) | +0.36 [-0.20, +0.95] (n=78) | +130.96 [-71.01, +344.87] (n=78) | 0.385 vs 0.436 |
| G1s-G0 | -0.06 [-0.29, +0.17] (n=78) | +0.06 [-0.22, +0.33] (n=78) | -0.12 [-0.44, +0.22] (n=78) | -0.28 [-0.89, +0.31] (n=78) | -6.77 [-209.94, +202.53] (n=78) | 0.436 vs 0.423 |
| G0-U | -0.05 [-0.28, +0.17] (n=78) | -0.09 [-0.36, +0.18] (n=78) | -0.14 [-0.47, +0.19] (n=78) | -0.29 [-0.91, +0.29] (n=78) | +234.28 [+22.56, +447.79] (n=78) | 0.423 vs 0.462 |
| S-U | +0.00 [-0.26, +0.27] (n=78) | +0.54 [+0.23, +0.85] (n=78) | +0.73 [+0.36, +1.10] (n=78) | +0.53 [-0.09, +1.15] (n=78) | +140.35 [-124.61, +408.16] (n=78) | 0.462 vs 0.462 |

### Round 1: hybrid and single-mechanism ablations (development seeds 11–12, all 27 contexts, matched conditions)
| arm | proposals | labelled set | continuation |
|---|---|---|---|
| U | 2.10b mixture | uniform random | random settled branch |
| G0 | mixture + 2 own-edge retries | 3 uniform + 2 bridge + 2 frontier + novelty | G0 value (novelty + tipping ease + fixture − not settled), ε = 0.2 |
| **GS** | **frozen-atlas top-2 per target mode (Phase 2.12 pool) + mixture + own-edge retries** | G0 | G0 |
| **G0c** | mixture | uniform random | G0 |
| **G0l** | mixture + own-edge retries | G0 | random |

All five arms were run anew under identical conditions (code snapshot s3, scene wall cap 300 s instead of the inherited 150 s, 10 units in parallel), so the frozen records of seeds 1–3 / 21–22 are not mixed in. Decision rule fixed before the data (DECISIONS 14): GS goes to a confirmation on untouched seeds 31–32 only if it gains ≥ 1.0 distinct nodes over U **and** loses < 0.5 face changes to G0 on these seeds; the ablations are reported, not confirmed.

### Round 1 (development seeds 11–12, all 27 contexts; FINAL, 270 sessions, 0 scenes wall-cut)
Outcome (DECISIONS 16): **GS fails the rule** (face changes vs G0 −0.70 [−2.22, +0.76]) and is not kept; **G0c (continuation rule only) equals G0** on every metric and beats U on nodes, transitions, face changes and curve AUC, so it is the variant carried forward; **G0l (labelled set only) loses the whole gain** (vs G0 −1.35 nodes, −0.94 face changes). On these seeds G0 also gains coverage over U (+1.63 nodes), which the frozen runs (150-s cap) did not show; the confirmation below tests whether that replicates on untouched seeds.

| arm | sessions | charged ticks | executed branches | distinct nodes (mean) | transitions (mean) | tool-induced settled face changes (sessions with ≥ 1) | with fixture contact | decisions in tip-ease ≥ 1 states | mapped edges executed (face changes) |
|---|---|---|---|---|---|---|---|---|---|
| U | 54 | 232,000 | 3,626 | 12.3 | 9.11 | 229 (27/54) | 107 | 338/708 | 0 (0) |
| G0 | 54 | 232,000 | 3,745 | 13.93 | 10.28 | 292 (28/54) | 141 | 373/712 | 0 (0) |
| GS | 54 | 232,000 | 3,687 | 13.83 | 9.7 | 254 (25/54) | 157 | 363/682 | 0 (0) |
| G0c | 54 | 232,000 | 3,619 | 13.65 | 10.06 | 298 (27/54) | 167 | 361/694 | 0 (0) |
| G0l | 54 | 232,000 | 3,711 | 12.57 | 9.06 | 241 (26/54) | 109 | 350/735 | 0 (0) |

| contrast | n pairs | Δ tool-induced face changes | wins / ties / losses | Δ fixture-assisted | Δ distinct nodes | Δ transitions |
|---|---|---|---|---|---|---|
| G0-U | 54 | +1.17 [+0.06, +2.28] (n=54) | 21/21/12 | +0.63 [-0.04, +1.35] (n=54) | +1.63 [+0.67, +2.65] (n=54) | +1.17 [+0.15, +2.26] (n=54) |
| GS-U | 54 | +0.46 [-1.07, +2.04] (n=54) | 17/23/14 | +0.93 [+0.02, +2.15] (n=54) | +1.54 [+0.43, +2.59] (n=54) | +0.59 [-0.33, +1.54] (n=54) |
| GS-G0 | 54 | -0.70 [-2.22, +0.76] (n=54) | 13/24/17 | +0.30 [-0.65, +1.43] (n=54) | -0.09 [-1.09, +0.81] (n=54) | -0.57 [-1.56, +0.43] (n=54) |
| G0c-U | 54 | +1.28 [+0.02, +2.57] (n=54) | 18/25/11 | +1.11 [-0.04, +2.13] (n=54) | +1.35 [+0.18, +2.58] (n=54) | +0.94 [-0.15, +2.00] (n=54) |
| G0l-U | 54 | +0.22 [-0.56, +0.98] (n=54) | 14/26/14 | +0.04 [-0.63, +0.70] (n=54) | +0.28 [-0.63, +1.30] (n=54) | -0.06 [-0.96, +0.83] (n=54) |
| G0c-G0 | 54 | +0.11 [-0.91, +1.26] (n=54) | 16/21/17 | +0.48 [-0.41, +1.33] (n=54) | -0.28 [-1.44, +0.85] (n=54) | -0.22 [-1.28, +0.81] (n=54) |
| G0l-G0 | 54 | -0.94 [-1.80, -0.17] (n=54) | 11/25/18 | -0.59 [-1.39, +0.20] (n=54) | -1.35 [-2.39, -0.33] (n=54) | -1.22 [-2.28, -0.22] (n=54) |
| G0l-G0c | 54 | -1.06 [-2.24, +0.02] (n=54) | 8/27/19 | -1.07 [-2.19, +0.15] (n=54) | -1.07 [-2.26, +0.04] (n=54) | -1.00 [-2.04, +0.00] (n=54) |

![iter](../../results/phase_2_13/figures/iter.png)

### Iteration confirmation (untouched seeds 31–33, all 27 contexts)
Seeds never used for any decision; U, G0 and G0c on seeds 31–33, GS (not kept, reported as a null) on 31–32 only; same snapshot and 300-s cap as round 1.

| arm | sessions | charged ticks | executed branches | distinct nodes (mean) | transitions (mean) | tool-induced settled face changes (sessions with ≥ 1) | with fixture contact | decisions in tip-ease ≥ 1 states | mapped edges executed (face changes) |
|---|---|---|---|---|---|---|---|---|---|
| U | 81 | 348,000 | 5,347 | 12.09 | 8.7 | 287 (42/81) | 134 | 476/1015 | 0 (0) |
| G0 | 81 | 348,000 | 5,252 | 13.06 | 9.17 | 389 (41/81) | 215 | 541/1019 | 0 (0) |
| GS | 54 | 232,000 | 3,721 | 13.85 | 9.33 | 266 (26/54) | 143 | 333/678 | 0 (0) |
| G0c | 81 | 348,000 | 5,365 | 13.77 | 9.89 | 470 (46/81) | 291 | 568/1036 | 0 (0) |

| contrast | n pairs | Δ tool-induced face changes | wins / ties / losses | Δ fixture-assisted | Δ distinct nodes | Δ transitions |
|---|---|---|---|---|---|---|
| G0-U | 81 | +1.26 [+0.20, +2.43] (n=81) | 25/42/14 | +1.00 [+0.09, +2.05] (n=81) | +0.97 [+0.16, +1.78] (n=81) | +0.47 [-0.21, +1.27] (n=81) |
| GS-U | 54 | +1.81 [+0.50, +3.17] (n=54) | 19/23/12 | +1.20 [+0.00, +2.37] (n=54) | +1.83 [+0.72, +2.89] (n=54) | +0.76 [-0.13, +1.69] (n=54) |
| GS-G0 | 54 | +0.89 [-0.32, +2.02] (n=54) | 16/27/11 | +0.80 [-0.04, +1.65] (n=54) | +1.26 [+0.35, +2.09] (n=54) | +0.67 [-0.07, +1.46] (n=54) |
| G0c-U | 81 | +2.26 [+0.89, +3.67] (n=81) | 34/37/10 | +1.94 [+0.72, +3.19] (n=81) | +1.68 [+0.69, +2.59] (n=81) | +1.19 [+0.37, +2.09] (n=81) |
| G0c-G0 | 81 | +1.00 [-0.37, +2.31] (n=81) | 25/39/17 | +0.94 [-0.18, +2.04] (n=81) | +0.70 [-0.18, +1.51] (n=81) | +0.72 [-0.01, +1.42] (n=81) |

![conf2](../../results/phase_2_13/figures/conf2.png)

### Pooled over round 1 and the confirmation (post hoc, for precision only; the confirmation alone is the clean evidence)
| contrast | n pairs (seeds) | Δ distinct nodes | Δ tool-induced face changes | wins / ties / losses | Δ fixture-assisted | totals (variant vs baseline) |
|---|---|---|---|---|---|---|
| G0c-U | 135 (11, 12, 31, 32, 33) | +1.55 [+0.82, +2.30] (n=135) | +1.87 [+0.93, +2.88] (n=135) | 52/62/21 | +1.61 [+0.73, +2.47] (n=135) | 768 vs 516 face changes; 1852 vs 1643 nodes |
| G0-U | 135 (11, 12, 31, 32, 33) | +1.24 [+0.61, +1.88] (n=135) | +1.22 [+0.44, +2.05] (n=135) | 46/63/26 | +0.85 [+0.23, +1.51] (n=135) | 681 vs 516 face changes; 1810 vs 1643 nodes |
| G0c-G0 | 135 (11, 12, 31, 32, 33) | +0.31 [-0.40, +0.98] (n=135) | +0.64 [-0.28, +1.58] (n=135) | 41/60/34 | +0.76 [+0.02, +1.52] (n=135) | 768 vs 681 face changes; 1852 vs 1810 nodes |
| GS-U | 108 (11, 12, 31, 32) | +1.69 [+0.89, +2.48] (n=108) | +1.14 [+0.14, +2.19] (n=108) | 36/46/26 | +1.06 [+0.32, +1.89] (n=108) | 520 vs 397 face changes; 1495 vs 1313 nodes |
| GS-G0 | 108 (11, 12, 31, 32) | +0.58 [-0.11, +1.26] (n=108) | +0.09 [-0.87, +1.07] (n=108) | 29/51/28 | +0.55 [-0.07, +1.24] (n=108) | 520 vs 510 face changes; 1495 vs 1432 nodes |

### Verdict of the iteration
**Exploration: yes, through one mechanism.** The state-aware choice of *which labelled branch to continue from* (novelty of the reached node, its geometric tipping ease, fixture proximity, settledness; ε = 0.2 random), on top of uniform proposals and a uniform labelled set (arm G0c), raises distinct reached states by about 14 % and tool-induced support-face changes by about 64 % at identical charged simulator ticks on untouched seeds (81 pairs, every interval excluding 0), on every seed. The graph-kernel labelled set, own-edge retries, mapped source edges and atlas proposals add nothing reliable on top of it. **Planning: no** — the face-change benchmark is physically capped (0 of 25 from flat starts for every controller). **Transfer: a small early-coverage effect only** (+0.33 nodes at 10 % of the budget), gone by half the budget. The pre-registered coverage null for G0 is most plausibly the 150-s scene-cap load confound (0 cut scenes in 1,405 here vs 5–13 % there) and is superseded for the coverage claim by these matched runs; the pre-registered face-change result stands.


## Transfer: mapped edges and aligned graphs
| arm | alignment | retrieved | instantiated (tool approach exists) | IK-feasible | executed | same mode as source | settled face change |
|---|---|---|---|---|---|---|---|
| G1 | flip | 72 | 55 | 44 | 37 | 13 | 10 |
| G1 | swap | 36 | 29 | 22 | 17 | 8 | 3 |
| G1 | same | 1734 | 1344 | 990 | 851 | 340 | 25 |
| G1s | flip | 462 | 348 | 262 | 221 | 93 | 6 |
| G1s | swap | 447 | 342 | 228 | 204 | 69 | 21 |
| G1s | same | 945 | 701 | 541 | 459 | 163 | 11 |

| source → destination (G1, seed 1) | nodes src / dst / shared (Jaccard) | transitions src / dst / shared (Jaccard) | source-only / target-only transitions | mapped edges: retrieved → instantiated → IK → executed → same mode → face change |
|---|---|---|---|---|
| A-1-i → B-1-i | 6 / 6 / 6 (1.0) | 35 / 25 / 21 (0.538) | 14 / 4 | 24 → 14 → 7 → 7 → 4 → 0 |
| A-1-i → A-2-i | 6 / 7 / 5 (0.625) | 35 / 38 / 22 (0.431) | 13 / 16 | 20 → 16 → 12 → 10 → 3 → 0 |

### Mapped edges per transferred session (H5: geometry distance of the nearest source vs what the mapped edges did)
| arm | seed | context | nearest source distance | mapped: retrieved | instantiated | IK | executed | same mode (rate) | face change | tool-induced face changes in the session |
|---|---|---|---|---|---|---|---|---|---|---|
| G1 | 1 | B-1-i | 1.376 | 24 | 14 | 7 | 7 | 4 (0.571) | 0 | 0 |
| G1 | 1 | C-1-i | 1.402 | 12 | 5 | 5 | 5 | 2 (0.4) | 0 | 0 |
| G1 | 1 | A-2-i | 0.565 | 20 | 16 | 12 | 10 | 3 (0.3) | 0 | 4 |
| G1 | 1 | A-3-i | 0.415 | 24 | 17 | 16 | 13 | 3 (0.231) | 2 | 6 |
| G1 | 1 | A-1-ii | 1.839 | 24 | 23 | 14 | 10 | 3 (0.3) | 0 | 3 |
| G1 | 1 | A-1-iii | 1.211 | 24 | 24 | 19 | 15 | 6 (0.4) | 0 | 0 |
| G1 | 1 | A-2-ii | 0.407 | 24 | 19 | 11 | 10 | 2 (0.2) | 0 | 0 |
| G1 | 1 | A-3-ii | 0.386 | 24 | 13 | 12 | 10 | 3 (0.3) | 0 | 0 |
| G1 | 1 | B-2-i | 0.457 | 24 | 17 | 13 | 11 | 6 (0.545) | 0 | 0 |
| G1 | 1 | A-2-iii | 0.475 | 24 | 22 | 16 | 14 | 5 (0.357) | 4 | 9 |
| G1 | 1 | C-2-i | 0.564 | 20 | 19 | 18 | 16 | 7 (0.438) | 0 | 0 |
| G1 | 1 | C-3-i | 0.415 | 24 | 18 | 14 | 13 | 6 (0.462) | 1 | 12 |
| G1 | 1 | B-3-i | 0.707 | 22 | 16 | 11 | 8 | 2 (0.25) | 0 | 0 |
| G1 | 1 | A-3-iii | 0.716 | 24 | 12 | 11 | 11 | 4 (0.364) | 0 | 0 |
| G1 | 1 | B-1-ii | 1.376 | 24 | 20 | 10 | 9 | 2 (0.222) | 0 | 0 |
| G1 | 1 | B-2-ii | 0.409 | 24 | 22 | 18 | 17 | 4 (0.235) | 0 | 0 |
| G1 | 1 | B-3-ii | 0.388 | 24 | 16 | 12 | 10 | 2 (0.2) | 0 | 5 |
| G1 | 1 | B-3-iii | 1.005 | 24 | 15 | 11 | 8 | 4 (0.5) | 0 | 0 |
| G1 | 1 | B-2-iii | 0.717 | 24 | 20 | 15 | 13 | 3 (0.231) | 2 | 25 |
| G1 | 1 | B-1-iii | 0.462 | 24 | 21 | 14 | 12 | 5 (0.417) | 0 | 1 |
| G1 | 1 | C-2-ii | 1.404 | 28 | 22 | 15 | 12 | 4 (0.333) | 0 | 0 |
| G1 | 1 | C-3-ii | 0.246 | 22 | 16 | 13 | 11 | 4 (0.364) | 2 | 2 |
| G1 | 1 | C-1-ii | 0.41 | 24 | 17 | 14 | 11 | 8 (0.727) | 1 | 10 |
| G1 | 1 | C-2-iii | 1.131 | 22 | 17 | 9 | 9 | 3 (0.333) | 0 | 0 |
| G1 | 1 | C-3-iii | 0.502 | 24 | 18 | 15 | 13 | 7 (0.538) | 0 | 0 |
| G1 | 1 | C-1-iii | 0.56 | 24 | 23 | 22 | 16 | 5 (0.312) | 0 | 0 |
| G1 | 2 | B-1-i | 1.376 | 24 | 19 | 14 | 11 | 6 (0.545) | 0 | 5 |
| G1 | 2 | C-1-i | 1.402 | 24 | 16 | 15 | 13 | 8 (0.615) | 0 | 0 |
| G1 | 2 | A-2-i | 0.565 | 24 | 23 | 20 | 14 | 6 (0.429) | 0 | 0 |
| G1 | 2 | A-3-i | 0.415 | 24 | 16 | 10 | 9 | 4 (0.444) | 0 | 0 |
| G1 | 2 | A-1-ii | 1.839 | 32 | 27 | 22 | 17 | 6 (0.353) | 1 | 2 |
| G1 | 2 | A-1-iii | 1.211 | 24 | 22 | 17 | 14 | 6 (0.429) | 0 | 0 |
| G1 | 2 | A-2-ii | 0.407 | 24 | 20 | 11 | 10 | 3 (0.3) | 0 | 0 |
| G1 | 2 | A-3-ii | 0.386 | 24 | 21 | 10 | 8 | 4 (0.5) | 0 | 0 |
| G1 | 2 | B-2-i | 0.457 | 24 | 19 | 18 | 16 | 9 (0.562) | 0 | 0 |
| G1 | 2 | A-2-iii | 0.475 | 24 | 21 | 16 | 14 | 8 (0.571) | 0 | 0 |
| G1 | 2 | C-2-i | 0.564 | 22 | 17 | 11 | 8 | 4 (0.5) | 3 | 18 |
| G1 | 2 | C-3-i | 0.415 | 24 | 15 | 10 | 8 | 4 (0.5) | 0 | 0 |
| G1 | 2 | B-3-i | 0.707 | 12 | 10 | 7 | 7 | 5 (0.714) | 0 | 0 |
| G1 | 2 | A-3-iii | 0.716 | 24 | 14 | 14 | 12 | 4 (0.333) | 0 | 0 |
| G1 | 2 | B-1-ii | 1.376 | 22 | 18 | 14 | 13 | 5 (0.385) | 0 | 1 |
| G1 | 2 | B-2-ii | 0.409 | 22 | 15 | 13 | 11 | 4 (0.364) | 0 | 0 |
| G1 | 2 | B-3-ii | 0.388 | 24 | 18 | 12 | 11 | 3 (0.273) | 2 | 11 |
| G1 | 2 | B-3-iii | 1.005 | 24 | 16 | 13 | 13 | 6 (0.462) | 1 | 2 |
| G1 | 2 | B-2-iii | 0.717 | 24 | 20 | 16 | 13 | 7 (0.538) | 0 | 0 |
| G1 | 2 | B-1-iii | 0.462 | 36 | 26 | 15 | 14 | 9 (0.643) | 0 | 0 |
| G1 | 2 | C-2-ii | 1.404 | 24 | 18 | 7 | 7 | 3 (0.429) | 1 | 22 |
| G1 | 2 | C-3-ii | 0.246 | 24 | 20 | 13 | 13 | 7 (0.538) | 0 | 0 |
| G1 | 2 | C-1-ii | 0.41 | 24 | 21 | 15 | 13 | 3 (0.231) | 0 | 0 |
| G1 | 2 | C-2-iii | 1.131 | 20 | 14 | 12 | 12 | 4 (0.333) | 0 | 0 |
| G1 | 2 | C-3-iii | 0.502 | 22 | 16 | 14 | 13 | 8 (0.615) | 0 | 0 |
| G1 | 2 | C-1-iii | 0.56 | 24 | 19 | 12 | 12 | 5 (0.417) | 1 | 1 |
| G1 | 3 | B-1-i | 1.376 | 22 | 19 | 6 | 5 | 2 (0.4) | 0 | 8 |
| G1 | 3 | C-1-i | 1.402 | 24 | 18 | 9 | 7 | 1 (0.143) | 0 | 0 |
| G1 | 3 | A-2-i | 0.565 | 22 | 22 | 15 | 13 | 6 (0.462) | 0 | 0 |
| G1 | 3 | A-3-i | 0.415 | 22 | 15 | 12 | 11 | 1 (0.091) | 0 | 0 |
| G1 | 3 | A-1-ii | 1.839 | 24 | 24 | 19 | 14 | 2 (0.143) | 0 | 1 |
| G1 | 3 | A-1-iii | 1.211 | 24 | 24 | 20 | 17 | 7 (0.412) | 3 | 5 |
| G1 | 3 | A-2-ii | 0.407 | 24 | 24 | 21 | 17 | 7 (0.412) | 1 | 3 |
| G1 | 3 | A-3-ii | 0.386 | 24 | 16 | 11 | 11 | 2 (0.182) | 0 | 0 |
| G1 | 3 | B-2-i | 0.457 | 24 | 16 | 15 | 14 | 6 (0.429) | 0 | 0 |
| G1 | 3 | A-2-iii | 0.475 | 36 | 24 | 13 | 12 | 6 (0.5) | 1 | 3 |
| G1 | 3 | C-2-i | 0.564 | 20 | 15 | 10 | 10 | 6 (0.6) | 0 | 0 |
| G1 | 3 | C-3-i | 0.415 | 22 | 18 | 12 | 11 | 7 (0.636) | 2 | 3 |
| G1 | 3 | B-3-i | 0.707 | 24 | 20 | 15 | 13 | 1 (0.077) | 2 | 1 |
| G1 | 3 | A-3-iii | 0.716 | 20 | 19 | 17 | 14 | 5 (0.357) | 6 | 23 |
| G1 | 3 | B-1-ii | 1.376 | 24 | 21 | 17 | 16 | 4 (0.25) | 1 | 2 |
| G1 | 3 | B-2-ii | 0.409 | 24 | 10 | 10 | 9 | 4 (0.444) | 0 | 0 |
| G1 | 3 | B-3-ii | 0.388 | 24 | 12 | 9 | 8 | 1 (0.125) | 0 | 0 |
| G1 | 3 | B-3-iii | 1.005 | 24 | 19 | 16 | 14 | 8 (0.571) | 0 | 14 |
| G1 | 3 | B-2-iii | 0.717 | 22 | 15 | 14 | 10 | 4 (0.4) | 0 | 0 |
| G1 | 3 | B-1-iii | 0.462 | 32 | 21 | 12 | 8 | 1 (0.125) | 0 | 10 |
| G1 | 3 | C-2-ii | 1.404 | 24 | 21 | 17 | 14 | 7 (0.5) | 0 | 0 |
| G1 | 3 | C-3-ii | 0.246 | 12 | 11 | 10 | 9 | 3 (0.333) | 0 | 0 |
| G1 | 3 | C-1-ii | 0.41 | 24 | 17 | 15 | 12 | 3 (0.25) | 0 | 0 |
| G1 | 3 | C-2-iii | 1.131 | 22 | 15 | 11 | 10 | 3 (0.3) | 1 | 2 |
| G1 | 3 | C-3-iii | 0.502 | 24 | 20 | 15 | 11 | 5 (0.455) | 0 | 0 |
| G1 | 3 | C-1-iii | 0.56 | 32 | 29 | 17 | 15 | 11 (0.733) | 0 | 0 |
| G1s | 1 | B-1-i | 1.376 | 18 | 13 | 8 | 8 | 2 (0.25) | 0 | 0 |
| G1s | 1 | C-1-i | 1.402 | 24 | 17 | 13 | 10 | 3 (0.3) | 0 | 0 |
| G1s | 1 | A-2-i | 0.565 | 24 | 21 | 15 | 12 | 4 (0.333) | 1 | 3 |
| G1s | 1 | A-3-i | 0.415 | 24 | 11 | 6 | 6 | 0 (0.0) | 1 | 4 |
| G1s | 1 | A-1-ii | 1.839 | 24 | 22 | 14 | 10 | 5 (0.5) | 0 | 0 |
| G1s | 1 | A-1-iii | 1.211 | 24 | 22 | 18 | 14 | 2 (0.143) | 1 | 1 |
| G1s | 1 | A-2-ii | 0.407 | 24 | 21 | 17 | 13 | 4 (0.308) | 0 | 0 |
| G1s | 1 | A-3-ii | 0.386 | 34 | 26 | 12 | 12 | 5 (0.417) | 2 | 6 |
| G1s | 1 | B-2-i | 0.457 | 22 | 16 | 11 | 10 | 6 (0.6) | 0 | 0 |
| G1s | 1 | A-2-iii | 0.475 | 24 | 14 | 12 | 11 | 1 (0.091) | 3 | 11 |
| G1s | 1 | C-2-i | 0.564 | 22 | 21 | 19 | 15 | 8 (0.533) | 0 | 0 |
| G1s | 1 | C-3-i | 0.415 | 24 | 17 | 10 | 9 | 3 (0.333) | 1 | 10 |
| G1s | 1 | B-3-i | 0.707 | 22 | 20 | 15 | 14 | 6 (0.429) | 0 | 0 |
| G1s | 1 | A-3-iii | 0.716 | 24 | 15 | 14 | 11 | 4 (0.364) | 0 | 0 |
| G1s | 1 | B-1-ii | 1.376 | 24 | 18 | 13 | 12 | 6 (0.5) | 1 | 3 |
| G1s | 1 | B-2-ii | 0.409 | 22 | 12 | 6 | 5 | 1 (0.2) | 0 | 0 |
| G1s | 1 | B-3-ii | 0.388 | 28 | 20 | 12 | 10 | 6 (0.6) | 1 | 5 |
| G1s | 1 | B-3-iii | 1.005 | 22 | 13 | 10 | 9 | 1 (0.111) | 0 | 0 |
| G1s | 1 | B-2-iii | 0.717 | 24 | 16 | 15 | 14 | 8 (0.571) | 2 | 14 |
| G1s | 1 | B-1-iii | 0.462 | 24 | 20 | 15 | 12 | 4 (0.333) | 0 | 2 |
| G1s | 1 | C-2-ii | 1.404 | 24 | 19 | 15 | 14 | 1 (0.071) | 0 | 0 |
| G1s | 1 | C-3-ii | 0.246 | 22 | 17 | 15 | 12 | 3 (0.25) | 3 | 7 |
| G1s | 1 | C-1-ii | 0.41 | 24 | 21 | 16 | 11 | 5 (0.455) | 0 | 2 |
| G1s | 1 | C-2-iii | 1.131 | 26 | 13 | 12 | 10 | 5 (0.5) | 0 | 0 |
| G1s | 1 | C-3-iii | 0.502 | 24 | 14 | 12 | 10 | 5 (0.5) | 0 | 0 |
| G1s | 1 | C-1-iii | 0.56 | 20 | 15 | 12 | 10 | 3 (0.3) | 0 | 0 |
| G1s | 2 | B-1-i | 1.376 | 24 | 19 | 10 | 10 | 4 (0.4) | 0 | 0 |
| G1s | 2 | C-1-i | 1.402 | 22 | 19 | 14 | 12 | 9 (0.75) | 0 | 0 |
| G1s | 2 | A-2-i | 0.565 | 24 | 19 | 15 | 11 | 4 (0.364) | 2 | 2 |
| G1s | 2 | A-3-i | 0.415 | 24 | 15 | 12 | 11 | 0 (0.0) | 0 | 0 |
| G1s | 2 | A-1-ii | 1.839 | 24 | 23 | 19 | 18 | 6 (0.333) | 0 | 2 |
| G1s | 2 | A-1-iii | 1.211 | 24 | 22 | 21 | 14 | 4 (0.286) | 0 | 3 |
| G1s | 2 | A-2-ii | 0.407 | 24 | 20 | 14 | 11 | 3 (0.273) | 0 | 0 |
| G1s | 2 | A-3-ii | 0.386 | 24 | 15 | 15 | 13 | 9 (0.692) | 0 | 0 |
| G1s | 2 | B-2-i | 0.457 | 24 | 19 | 12 | 12 | 4 (0.333) | 0 | 0 |
| G1s | 2 | A-2-iii | 0.475 | 24 | 21 | 12 | 10 | 5 (0.5) | 0 | 0 |
| G1s | 2 | C-2-i | 0.564 | 22 | 14 | 9 | 9 | 1 (0.111) | 3 | 7 |
| G1s | 2 | C-3-i | 0.415 | 20 | 6 | 3 | 3 | 0 (0.0) | 0 | 0 |
| G1s | 2 | B-3-i | 0.707 | 22 | 13 | 8 | 7 | 2 (0.286) | 0 | 0 |
| G1s | 2 | A-3-iii | 0.716 | 24 | 16 | 13 | 12 | 5 (0.417) | 0 | 0 |
| G1s | 2 | B-1-ii | 1.376 | 22 | 22 | 18 | 17 | 8 (0.471) | 0 | 2 |
| G1s | 2 | B-2-ii | 0.409 | 24 | 23 | 17 | 12 | 2 (0.167) | 0 | 0 |
| G1s | 2 | B-3-ii | 0.388 | 24 | 22 | 17 | 16 | 6 (0.375) | 1 | 15 |
| G1s | 2 | B-3-iii | 1.005 | 18 | 15 | 12 | 10 | 3 (0.3) | 0 | 0 |
| G1s | 2 | B-2-iii | 0.717 | 24 | 21 | 15 | 12 | 8 (0.667) | 0 | 0 |
| G1s | 2 | B-1-iii | 0.462 | 36 | 21 | 12 | 10 | 3 (0.3) | 0 | 0 |
| G1s | 2 | C-2-ii | 1.404 | 24 | 22 | 15 | 14 | 3 (0.214) | 2 | 16 |
| G1s | 2 | C-3-ii | 0.246 | 24 | 17 | 15 | 14 | 5 (0.357) | 0 | 0 |
| G1s | 2 | C-1-ii | 0.41 | 24 | 21 | 15 | 13 | 5 (0.385) | 0 | 1 |
| G1s | 2 | C-2-iii | 1.131 | 34 | 22 | 16 | 15 | 6 (0.4) | 0 | 0 |
| G1s | 2 | C-3-iii | 0.502 | 12 | 11 | 11 | 8 | 3 (0.375) | 0 | 0 |
| G1s | 2 | C-1-iii | 0.56 | 24 | 21 | 15 | 11 | 7 (0.636) | 0 | 2 |
| G1s | 3 | B-1-i | 1.376 | 24 | 21 | 14 | 10 | 5 (0.5) | 0 | 0 |
| G1s | 3 | C-1-i | 1.402 | 24 | 20 | 14 | 13 | 0 (0.0) | 0 | 0 |
| G1s | 3 | A-2-i | 0.565 | 24 | 21 | 11 | 11 | 7 (0.636) | 0 | 0 |
| G1s | 3 | A-3-i | 0.415 | 24 | 21 | 15 | 11 | 4 (0.364) | 0 | 0 |
| G1s | 3 | A-1-ii | 1.839 | 20 | 18 | 14 | 8 | 5 (0.625) | 0 | 16 |
| G1s | 3 | A-1-iii | 1.211 | 24 | 24 | 19 | 16 | 5 (0.312) | 1 | 2 |
| G1s | 3 | A-2-ii | 0.407 | 24 | 16 | 13 | 12 | 3 (0.25) | 0 | 7 |
| G1s | 3 | A-3-ii | 0.386 | 24 | 15 | 7 | 7 | 2 (0.286) | 0 | 0 |
| G1s | 3 | B-2-i | 0.457 | 24 | 18 | 15 | 14 | 8 (0.571) | 0 | 0 |
| G1s | 3 | A-2-iii | 0.475 | 30 | 21 | 13 | 13 | 8 (0.615) | 0 | 2 |
| G1s | 3 | C-2-i | 0.564 | 24 | 13 | 11 | 9 | 6 (0.667) | 0 | 0 |
| G1s | 3 | C-3-i | 0.415 | 24 | 20 | 12 | 11 | 4 (0.364) | 3 | 7 |
| G1s | 3 | B-3-i | 0.707 | 24 | 15 | 13 | 12 | 2 (0.167) | 2 | 7 |
| G1s | 3 | A-3-iii | 0.716 | 24 | 22 | 20 | 18 | 8 (0.444) | 3 | 17 |
| G1s | 3 | B-1-ii | 1.376 | 24 | 20 | 20 | 16 | 4 (0.25) | 0 | 4 |
| G1s | 3 | B-2-ii | 0.409 | 22 | 12 | 8 | 8 | 5 (0.625) | 0 | 1 |
| G1s | 3 | B-3-ii | 0.388 | 24 | 11 | 9 | 7 | 1 (0.143) | 0 | 1 |
| G1s | 3 | B-3-iii | 1.005 | 20 | 14 | 9 | 8 | 1 (0.125) | 2 | 21 |
| G1s | 3 | B-2-iii | 0.717 | 24 | 11 | 8 | 8 | 2 (0.25) | 0 | 0 |
| G1s | 3 | B-1-iii | 0.462 | 24 | 11 | 5 | 5 | 2 (0.4) | 2 | 9 |
| G1s | 3 | C-2-ii | 1.404 | 24 | 14 | 13 | 11 | 6 (0.545) | 0 | 0 |
| G1s | 3 | C-3-ii | 0.246 | 24 | 17 | 14 | 11 | 2 (0.182) | 0 | 0 |
| G1s | 3 | C-1-ii | 0.41 | 24 | 20 | 14 | 14 | 3 (0.214) | 0 | 0 |
| G1s | 3 | C-2-iii | 1.131 | 24 | 20 | 18 | 16 | 5 (0.312) | 1 | 6 |
| G1s | 3 | C-3-iii | 0.502 | 24 | 21 | 14 | 14 | 4 (0.286) | 0 | 0 |
| G1s | 3 | C-1-iii | 0.56 | 24 | 22 | 16 | 12 | 7 (0.583) | 0 | 0 |

![dna](../../results/phase_2_13/figures/dna.png)
![funnel](../../results/phase_2_13/figures/funnel.png)

## World model (H4 / E5): same architecture, same updates, U play vs G1 play
Free-running prediction error on 1895 held-out labelled rollouts (seed-3 sessions of every arm; never in any training set), combined error = rotation / 30 deg + COM position / 3 cm (the task tolerances), mean over rollouts of each realised motion class (first match: tipped, fell back, slid, stayed) at 10 / 30 / 60 ticks; `arm:X` = rollouts produced by play arm X. Lower is better. Both fine-tunes used identical settings (c5w warm start, 600 steps, lr 2e-4, equal charged play budgets by design).

| model | all @30 | tipped @30 | fell back @30 | slid @30 | stayed @30 | arm:U @30 | arm:S @30 | arm:G0 @30 | arm:G1 @30 | arm:G1s @30 | all @10 | all @60 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no-motion baseline | 2.031 (n=1316) | 6.324 (n=121) | 2.926 (n=34) | 2.621 (n=629) | 0.299 (n=532) | 1.752 (n=278) | 2.326 (n=303) | 2.013 (n=252) | 1.979 (n=239) | 2.051 (n=244) | 1.259 (n=1895) | 1.296 (n=786) |
| c5w (Phase 2.10 WM, no fine-tune) | 0.874 (n=1316) | 2.036 (n=121) | 1.981 (n=34) | 1.014 (n=629) | 0.373 (n=532) | 0.802 (n=278) | 1.079 (n=303) | 0.824 (n=252) | 0.785 (n=239) | 0.840 (n=244) | 0.538 (n=1895) | 1.058 (n=786) |
| WM_U · c5w fine-tuned on U play (seeds 1–2) | 0.862 (n=1316) | 2.103 (n=121) | 1.991 (n=34) | 0.969 (n=629) | 0.380 (n=532) | 0.807 (n=278) | 1.050 (n=303) | 0.794 (n=252) | 0.793 (n=239) | 0.828 (n=244) | 0.532 (n=1895) | 1.006 (n=786) |
| WM_G · c5w fine-tuned on G1 play (seeds 1–2) | 0.884 (n=1316) | 2.083 (n=121) | 2.084 (n=34) | 1.000 (n=629) | 0.396 (n=532) | 0.782 (n=278) | 1.102 (n=303) | 0.819 (n=252) | 0.817 (n=239) | 0.861 (n=244) | 0.536 (n=1895) | 1.029 (n=786) |

| model | tip-onset record |
|---|---|
| c5w (Phase 2.10 WM, no fine-tune) | {"n": 210, "detected": 0.852, "onset_err_median": 2.0} |
| WM_U · c5w fine-tuned on U play (seeds 1–2) | {"n": 210, "detected": 0.857, "onset_err_median": 2.0} |
| WM_G · c5w fine-tuned on G1 play (seeds 1–2) | {"n": 210, "detected": 0.881, "onset_err_median": 2.0} |

*Keys available in the record: all, arm:G0, arm:G1, arm:G1s, arm:S, arm:U, fell back, fixture contact, slid, stayed, tipped.*

## Graph-informed MPC (H3): same world model, same scored count, same trials
| planner | records (valid / invalid / pending of 135) | successes / valid | face-change goals | turn-about-vertical goals | position goals | median ticks to success | planning ms per call | graph candidates: retrieved → instantiated → decisions executing one |
|---|---|---|---|---|---|---|---|---|
| M0 · baseline primitive MPC (ours210, c5w WM, 24 scored) | 135 (115 / 20 / 0) | 40/115 | 5/54 | 24/44 | 11/17 | 156.0 | 325.4 | 0 → 0 → 0 of 1175 |
| M1 · graph-MPC (same WM, same scored count; verified-edge candidates first) | 135 (114 / 21 / 0) | 45/114 | 6/53 | 26/44 | 13/17 | 157.0 | 363.1 | 26620 → 6844 → 164 of 1143 |
| M2 · shuffled-source graph-MPC (control) | 54 (53 / 1 / 81) | 5/53 | 5/53 | 0/0 | 0/0 | 161.0 | 351.1 | 12276 → 3992 → 108 of 664 |
| M3 · graph-MPC + trust (development variant) | 54 (53 / 1 / 81) | 5/53 | 5/53 | 0/0 | 0/0 | 320.0 | 393.8 | 16830 → 4206 → 149 of 708 |

| paired contrast (same trials, same WM) | n valid pairs | Δ success (points) | only the graph planner / only M0 | face-change goals: planner / M0 (n) | Δ points on face-change goals |
|---|---|---|---|---|---|
| M1-M0 | 114 | +4.39 [-2.65, +11.40] (n=114) | 12 / 7 | 6 / 5 (53) | +1.89 [-5.66, +9.43] (n=53) |
| M2-M0 | 53 | +0.00 [-7.55, +7.55] (n=53) | 2 / 2 | 5 / 5 (53) | +0.00 [-7.55, +7.55] (n=53) |
| M3-M0 | 53 | +0.00 [-7.55, +7.55] (n=53) | 2 / 2 | 5 / 5 (53) | +0.00 [-7.55, +7.55] (n=53) |

*Trials: `MANIFEST_213.json` (27 training contexts × 2 reorientation (one turn about the vertical, one support-face change), 1 reposition, 2 repose), 2.10b protocol (30 deg / 3 cm, stop at the validated success, 600-tick cap). The face-change strata (reorientation 'face' and repose 'face', 54 trials) were run first for every planner as the small-scale test; M0 and M1 then on all 135. Success is observed in the simulator; the world model never decides it.*

## Where the arms spend their decisions, and what the oracle says about those states
| arm | tipping-ease tercile of the visited state | states probed | mean ease | executed of 100 | P(a tipping candidate exists) | tipping branches per state |
|---|---|---|---|---|---|---|
| U | low | 14 | 0.91 | 45.1 | 0.14 | 0.14 |
| U | middle | 14 | 1.0 | 44.2 | 0.21 | 1.43 |
| U | high | 14 | 1.84 | 48.1 | 0.36 | 3.21 |
| S | low | 14 | 0.92 | 44.2 | 0.21 | 0.21 |
| S | middle | 14 | 0.96 | 45.7 | 0.21 | 0.36 |
| S | high | 14 | 1.19 | 49.8 | 0.14 | 2.86 |
| G0 | low | 14 | 0.93 | 48.7 | 0.14 | 0.36 |
| G0 | middle | 14 | 1.46 | 49.0 | 0.43 | 2.36 |
| G0 | high | 14 | 8.54 | 47.6 | 0.50 | 5.43 |
| G1 | low | 14 | 0.89 | 47.8 | 0.14 | 0.36 |
| G1 | middle | 14 | 0.95 | 44.9 | 0.21 | 0.36 |
| G1 | high | 14 | 2.06 | 48.8 | 0.50 | 5.86 |

![ease](../../results/phase_2_13/figures/ease.png)

## Failures and limitations
- Family-level and 8/8/8 / 4/4/4 generalisation were declared but not run in the 12 h; the study is a 3 × 3 × 3 training-family mechanism test with 2 seeds.
- The graph policy uses only geometric tipping ease and its own/mapped edge statistics; the oracle probe is post hoc and never fed back.
- The world model and the planner were not retrained or changed here unless the MPC/WM sections above say otherwise; H3/H4 are untested in that case.
- Every arm shares the generic instantiation loss of Phase 2.12 (about half of the sampled contacts admit no tool approach).

## Reproduction and provenance
Branch `nov_5_contact_graph_2_13`, commit 6a5065d. Code snapshot used by the jobs: `results/phase_2_13/snap/s1/`. Records `results/phase_2_13/play/<arm>/s<seed>/<ctx>/` (index.json with the decision path, rec_*.json, trace_*.json proposal ledger with the mapped-edge funnel, ticks_*.npz per-tick replay logs, states_*.npz saved decision states, graph.json edge ledger, resource_log.csv). Probes `results/phase_2_13/probe/`. Summary `results/phase_2_13/summary.json`; figures `results/phase_2_13/figures/`; videos `results/phase_2_13/videos/` (copies in `interesting_results/213/`). Resume commands in `HANDOFF_213.md`.
