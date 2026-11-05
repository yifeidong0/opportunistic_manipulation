# Phase 2.13 results — transferable contact-transition graphs

Updated 2026-11-05 23:24 CET. **Status: PARTIAL — play running at 23:25 (seeds 1–2 at 11–15 of 27 contexts per arm, seed 3 at 6–7); every number below is partial and changes as sessions complete; no verdict yet.** Built by `scripts/v213/page213.py` from `results/phase_2_13/summary.json` (commit 18000cc); design frozen 2026-11-05 22:10 CET (`DESIGN_213.json`, sha 4ee16605c2b3). Simulation only (ManiSkill 3 CPU PhysX, xArm7 holding a rigid everyday object as the tool). Phase 2.10b/2.12 numbers are context, never matched evidence.

## What is being tested (four lines)
1. Phase 2.12 found that transferred contact rankings are real but are spent in states that cannot tip: tipping is a property of the *state*. 2. Phase 2.13 builds, during goal-free play, a directed contact-transition graph (nodes = canonical gravity cell × fixture relation of the object configuration, edges = executed branches with their realised contact trace) and uses it to choose which branches to label and **which state to continue from** (G0), and to map frozen edges from earlier tool/object/fixture contexts (G1). 3. Controls at identical charged simulator ticks on identical scenes: uniform play (U), the frozen state-blind atlas of 2.12 (S) and shuffled sources (G1s). 4. 27 contexts = 3 tools × 3 objects × 3 fixtures in a frozen curriculum; anchor 12,000 ticks, every other context 4,000; seeds 1–2.

## Verdict
**PENDING** — the verdict is written by hand once the paired sessions are complete; nothing below is a finding until then.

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

## Play: coverage and rare events (all complete sessions)
| arm | sessions (complete / partial) | charged ticks | executed branches | distinct nodes (mean / session) | distinct transitions (mean) | nodes per 1k ticks | AUC nodes | tool-induced settled face changes (sessions with ≥ 1) | … with fixture contact | passive face changes | tip onsets | decisions in tip-ease ≥ 1 states | ticks > 45 N per 1k | peak RSS MB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| U · uniform play (Phase 2.10b arm A) | 37 / 1 | 172,000 | 2,823 | 12.76 | 8.27 | 2.82 | 7.83 | 74 (15/37) | 38 (9) | 7 | 113 | 276/502 | 212.0 | 684 |
| S · frozen state-blind contact atlas (Phase 2.12 Ez) | 29 / 1 | 140,000 | 2,473 | 15.34 | 9.07 | 3.33 | 9.45 | 38 (11/29) | 18 (7) | 15 | 81 | 249/428 | 182.2 | 746 |
| G0 · graph-frontier play, no source | 35 / 2 | 164,000 | 2,609 | 12.69 | 8.11 | 2.795 | 7.724 | 65 (11/35) | 40 (7) | 17 | 99 | 279/467 | 228.4 | 576 |
| G1 · graph-frontier play + mapped frozen sources | 34 / 2 | 160,000 | 2,553 | 12.74 | 8.06 | 2.777 | 7.979 | 78 (13/34) | 47 (8) | 16 | 117 | 255/442 | 223.1 | 683 |
| G1s · same with shuffled sources (control) | 34 / 2 | 160,000 | 2,582 | 13.53 | 9.94 | 2.985 | 8.157 | 83 (15/34) | 57 (11) | 28 | 134 | 270/457 | 215.7 | 682 |

Anchor determinism (G0, G1, G1s share the code path without a source on A-1-i; must coincide): {"1": {"edges": [225, 225, 225], "nodes": [30, 30, 30], "tool_tips": [1, 1, 1], "identical": true}, "2": {"edges": [187, 187, 187], "nodes": [27, 27, 27], "tool_tips": [8, 8, 8], "identical": true}, "3": {"edges": [191, 191, 191], "nodes": [22, 26, 24], "tool_tips": [0, 1, 0], "identical": false}}.

![coverage](../../results/phase_2_13/figures/coverage.png)

### Paired contrasts (cluster bootstrap over (context, seed), 2,000 resamples, 95 % intervals)
| contrast (paired by context × seed) | n pairs | Δ distinct nodes | Δ distinct transitions | Δ AUC nodes | Δ tool-induced face changes | Δ fixture-assisted | Δ tippable decisions | wins / ties / losses (nodes) | transferred contexts only: Δ nodes | Δ face changes |
|---|---|---|---|---|---|---|---|---|---|---|
| G0-U | 35 | +0.34 [-0.66, +1.46] (n=35) | +0.34 [-0.49, +1.20] (n=35) | -0.07 [-0.76, +0.60] (n=35) | +0.51 [-0.46, +1.71] (n=35) | +0.60 [-0.23, +1.60] (n=35) | +0.31 [-0.60, +1.14] (n=35) | 15/5/15 | +0.47 [-0.59, +1.66] (n=32) | +0.72 [-0.28, +2.03] (n=32) |
| G1-U | 34 | +0.32 [-0.82, +1.47] (n=34) | +0.27 [-0.59, +1.15] (n=34) | +0.13 [-0.54, +0.76] (n=34) | +0.94 [-0.12, +2.29] (n=34) | +0.82 [-0.12, +2.15] (n=34) | -0.03 [-1.09, +0.88] (n=34) | 14/6/14 | +0.32 [-0.87, +1.45] (n=31) | +1.16 [+0.00, +2.58] (n=31) |
| S-U | 29 | +2.48 [+1.48, +3.59] (n=29) | +1.14 [+0.14, +2.24] (n=29) | +1.29 [+0.42, +2.16] (n=29) | -0.10 [-0.52, +0.34] (n=29) | +0.03 [-0.52, +0.62] (n=29) | +0.28 [-0.66, +1.38] (n=29) | 19/7/3 | +2.54 [+1.46, +3.65] (n=26) | -0.04 [-0.42, +0.39] (n=26) |
| G1-G0 | 34 | +0.09 [-0.88, +1.06] (n=34) | +0.03 [-0.77, +0.82] (n=34) | +0.28 [-0.20, +0.75] (n=34) | +0.47 [-0.47, +1.50] (n=34) | +0.21 [-0.73, +1.35] (n=34) | -0.18 [-0.77, +0.41] (n=34) | 15/8/11 | -0.03 [-1.03, +0.97] (n=31) | +0.48 [-0.48, +1.61] (n=31) |
| G1-G1s | 32 | -0.03 [-1.44, +1.25] (n=32) | -1.56 [-3.22, -0.19] (n=32) | +0.21 [-0.57, +1.03] (n=32) | +0.12 [-1.22, +1.44] (n=32) | -0.19 [-1.59, +1.09] (n=32) | +0.06 [-0.66, +0.75] (n=32) | 14/9/9 | -0.10 [-1.59, +1.28] (n=29) | +0.10 [-1.34, +1.55] (n=29) |
| G1s-G0 | 33 | +0.33 [-0.91, +1.64] (n=33) | +1.61 [+0.52, +2.88] (n=33) | +0.08 [-0.59, +0.81] (n=33) | +0.33 [-0.58, +1.51] (n=33) | +0.39 [-0.52, +1.54] (n=33) | -0.42 [-1.15, +0.21] (n=33) | 12/8/13 | +0.30 [-1.10, +1.67] (n=30) | +0.37 [-0.67, +1.60] (n=30) |
| G1s-U | 34 | +0.73 [-0.62, +2.21] (n=34) | +1.88 [+0.59, +3.32] (n=34) | +0.12 [-0.54, +0.77] (n=34) | +0.68 [-0.50, +2.09] (n=34) | +0.88 [-0.15, +2.12] (n=34) | -0.06 [-1.09, +0.88] (n=34) | 18/2/14 | +0.84 [-0.58, +2.42] (n=31) | +0.90 [-0.35, +2.29] (n=31) |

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
| fixture | S | 5 | 16.6 | 10.8 | 1.6 | 0.6 |
| fixture | G0 | 6 | 12.5 | 7.33 | 1.17 | 0.17 |
| fixture | G1 | 5 | 14.6 | 8.4 | 1.2 | 1.0 |
| fixture | G1s | 6 | 15.67 | 11.5 | 4.0 | 3.33 |
| anchor | U | 3 | 27.33 | 17.0 | 4.67 | 3.33 |
| anchor | S | 3 | 29.33 | 17.67 | 4.0 | 2.0 |
| anchor | G0 | 3 | 26.33 | 16.0 | 3.0 | 2.0 |
| anchor | G1 | 3 | 27.67 | 17.0 | 3.33 | 2.0 |
| anchor | G1s | 3 | 27.0 | 16.67 | 3.0 | 2.0 |
| later | U | 16 | 11.19 | 7.81 | 2.19 | 1.31 |
| later | S | 9 | 11.78 | 6.22 | 0.22 | 0.0 |
| later | G0 | 14 | 10.14 | 7.0 | 2.79 | 1.93 |
| later | G1 | 14 | 9.5 | 6.43 | 2.79 | 2.0 |
| later | G1s | 13 | 12.0 | 9.69 | 3.15 | 2.23 |

![tips](../../results/phase_2_13/figures/tips.png)

## Transfer: mapped edges and aligned graphs
| arm | alignment | retrieved | instantiated (tool approach exists) | IK-feasible | executed | same mode as source | settled face change |
|---|---|---|---|---|---|---|---|
| G1 | flip | 34 | 23 | 20 | 17 | 9 | 3 |
| G1 | swap | 34 | 27 | 21 | 16 | 8 | 2 |
| G1 | same | 642 | 517 | 369 | 308 | 120 | 6 |
| G1s | flip | 164 | 135 | 98 | 79 | 31 | 3 |
| G1s | swap | 225 | 189 | 119 | 106 | 35 | 7 |
| G1s | same | 343 | 250 | 194 | 160 | 55 | 5 |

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
| G1 | 3 | B-1-i | 1.376 | 22 | 19 | 6 | 5 | 2 (0.4) | 0 | 8 |
| G1 | 3 | C-1-i | 1.402 | 24 | 18 | 9 | 7 | 1 (0.143) | 0 | 0 |
| G1 | 3 | A-2-i | 0.565 | 22 | 22 | 15 | 13 | 6 (0.462) | 0 | 0 |
| G1 | 3 | A-3-i | 0.415 | 22 | 15 | 12 | 11 | 1 (0.091) | 0 | 0 |
| G1 | 3 | A-1-ii | 1.839 | 24 | 24 | 19 | 14 | 2 (0.143) | 0 | 1 |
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
| G1s | 3 | B-1-i | 1.376 | 24 | 21 | 14 | 10 | 5 (0.5) | 0 | 0 |
| G1s | 3 | C-1-i | 1.402 | 24 | 20 | 14 | 13 | 0 (0.0) | 0 | 0 |
| G1s | 3 | A-2-i | 0.565 | 24 | 21 | 11 | 11 | 7 (0.636) | 0 | 0 |
| G1s | 3 | A-3-i | 0.415 | 24 | 21 | 15 | 11 | 4 (0.364) | 0 | 0 |
| G1s | 3 | A-1-ii | 1.839 | 20 | 18 | 14 | 8 | 5 (0.625) | 0 | 16 |
| G1s | 3 | A-1-iii | 1.211 | 24 | 24 | 19 | 16 | 5 (0.312) | 1 | 2 |
| G1s | 3 | A-2-ii | 0.407 | 24 | 16 | 13 | 12 | 3 (0.25) | 0 | 7 |

![dna](../../results/phase_2_13/figures/dna.png)
![funnel](../../results/phase_2_13/figures/funnel.png)

## Where the arms spend their decisions, and what the oracle says about those states
| arm | tipping-ease tercile of the visited state | states probed | mean ease | executed of 100 | P(a tipping candidate exists) | tipping branches per state |
|---|---|---|---|---|---|---|
| U | low | 10 | 0.82 | 43.7 | 0.10 | 0.1 |
| U | middle | 10 | 0.95 | 45.2 | 0.20 | 1.8 |
| U | high | 10 | 2.12 | 47.0 | 0.40 | 4.3 |
| S | low | 8 | 1.0 | 46.8 | 0.25 | 0.25 |
| S | middle | 8 | 1.04 | 45.6 | 0.12 | 0.12 |
| S | high | 7 | 1.14 | 44.0 | 0.00 | 0.0 |
| G0 | low | 8 | 1.0 | 43.9 | 0.00 | 0.0 |
| G0 | middle | 8 | 1.31 | 49.1 | 0.25 | 1.75 |
| G0 | high | 7 | 1.46 | 38.9 | 0.29 | 0.71 |
| G1 | low | 6 | 1.09 | 41.8 | 0.00 | 0.0 |
| G1 | middle | 6 | 1.12 | 35.3 | 0.17 | 0.17 |
| G1 | high | 6 | 1.21 | 44.5 | 0.17 | 0.17 |

![ease](../../results/phase_2_13/figures/ease.png)

## Failures and limitations
- Family-level and 8/8/8 / 4/4/4 generalisation were declared but not run in the 12 h; the study is a 3 × 3 × 3 training-family mechanism test with 2 seeds.
- The graph policy uses only geometric tipping ease and its own/mapped edge statistics; the oracle probe is post hoc and never fed back.
- The world model and the planner were not retrained or changed here unless the MPC/WM sections above say otherwise; H3/H4 are untested in that case.
- Every arm shares the generic instantiation loss of Phase 2.12 (about half of the sampled contacts admit no tool approach).

## Reproduction and provenance
Branch `nov_5_contact_graph_2_13`, commit 18000cc. Code snapshot used by the jobs: `results/phase_2_13/snap/s1/`. Records `results/phase_2_13/play/<arm>/s<seed>/<ctx>/` (index.json with the decision path, rec_*.json, trace_*.json proposal ledger with the mapped-edge funnel, ticks_*.npz per-tick replay logs, states_*.npz saved decision states, graph.json edge ledger, resource_log.csv). Probes `results/phase_2_13/probe/`. Summary `results/phase_2_13/summary.json`; figures `results/phase_2_13/figures/`; videos `results/phase_2_13/videos/` (copies in `interesting_results/213/`). Resume commands in `HANDOFF_213.md`.
