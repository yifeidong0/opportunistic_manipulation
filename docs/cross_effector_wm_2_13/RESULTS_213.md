# Phase 2.13 results — transferable contact-transition graphs

Updated 2026-11-06 00:14 CET. **Status: PARTIAL — 00:15: frozen seeds 1–2 almost complete (U and G1 seed 1 done), seed 3 at 16–20 of 27; MPC face-change trials and final videos started; numbers change as sessions complete; no verdict yet.** Built by `scripts/v213/page213.py` from `results/phase_2_13/summary.json` (commit 47e5785); design frozen 2026-11-05 22:10 CET (`DESIGN_213.json`, sha 4ee16605c2b3). Simulation only (ManiSkill 3 CPU PhysX, xArm7 holding a rigid everyday object as the tool). Phase 2.10b/2.12 numbers are context, never matched evidence.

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
| U · uniform play (Phase 2.10b arm A) | 74 / 1 | 320,000 | 5,025 | 11.97 | 8.22 | 2.809 | 7.662 | 174 (35/74) | 79 (19) | 33 | 274 | 433/973 | 236.3 | 684 |
| S · frozen state-blind contact atlas (Phase 2.12 Ez) | 59 / 1 | 260,000 | 4,489 | 14.47 | 9.46 | 3.37 | 8.869 | 131 (28/59) | 66 (19) | 36 | 216 | 368/794 | 195.9 | 747 |
| G0 · graph-frontier play, no source | 71 / 2 | 308,000 | 4,799 | 12.34 | 8.39 | 2.899 | 7.573 | 240 (31/71) | 133 (23) | 46 | 337 | 422/913 | 234.7 | 682 |
| G1 · graph-frontier play + mapped frozen sources | 71 / 1 | 308,000 | 4,807 | 12.17 | 8.15 | 2.847 | 7.589 | 197 (29/71) | 101 (19) | 33 | 287 | 419/890 | 231.0 | 683 |
| G1s · same with shuffled sources (control) | 68 / 2 | 296,000 | 4,635 | 12.5 | 9.01 | 2.926 | 7.443 | 210 (33/68) | 112 (23) | 50 | 301 | 403/867 | 226.7 | 695 |

Anchor determinism (G0, G1, G1s share the code path without a source on A-1-i; must coincide): {"1": {"edges": [225, 225, 225], "nodes": [30, 30, 30], "tool_tips": [1, 1, 1], "identical": true}, "2": {"edges": [187, 187, 187], "nodes": [27, 27, 27], "tool_tips": [8, 8, 8], "identical": true}, "3": {"edges": [191, 191, 191], "nodes": [22, 26, 24], "tool_tips": [0, 1, 0], "identical": false}}.

![coverage](../../results/phase_2_13/figures/coverage.png)

### Paired contrasts (cluster bootstrap over (context, seed), 2,000 resamples, 95 % intervals)
| contrast (paired by context × seed) | n pairs | Δ distinct nodes | Δ distinct transitions | Δ AUC nodes | Δ tool-induced face changes | Δ fixture-assisted | Δ tippable decisions | wins / ties / losses (nodes) | transferred contexts only: Δ nodes | Δ face changes |
|---|---|---|---|---|---|---|---|---|---|---|
| G0-U | 71 | +0.44 [-0.41, +1.20] (n=71) | +0.32 [-0.59, +1.25] (n=71) | -0.04 [-0.56, +0.43] (n=71) | +1.07 [-0.07, +2.25] (n=71) | +0.76 [-0.06, +1.63] (n=71) | +0.39 [-0.20, +0.97] (n=71) | 35/9/27 | +0.50 [-0.31, +1.25] (n=68) | +1.19 [+0.04, +2.43] (n=68) |
| G1-U | 71 | +0.14 [-0.76, +1.07] (n=71) | -0.01 [-0.87, +0.89] (n=71) | -0.10 [-0.58, +0.40] (n=71) | +0.48 [-0.66, +1.70] (n=71) | +0.31 [-0.52, +1.23] (n=71) | +0.15 [-0.45, +0.76] (n=71) | 28/13/30 | +0.13 [-0.78, +1.00] (n=68) | +0.56 [-0.62, +1.81] (n=68) |
| S-U | 59 | +2.20 [+1.00, +3.27] (n=59) | +1.14 [+0.07, +2.08] (n=59) | +1.08 [+0.47, +1.66] (n=59) | -0.14 [-1.02, +0.59] (n=59) | +0.03 [-0.68, +0.66] (n=59) | +0.00 [-0.58, +0.64] (n=59) | 37/10/12 | +2.21 [+1.04, +3.41] (n=56) | -0.11 [-1.00, +0.66] (n=56) |
| G1-G0 | 70 | -0.19 [-0.99, +0.56] (n=70) | -0.26 [-1.01, +0.44] (n=70) | +0.06 [-0.38, +0.48] (n=70) | -0.57 [-1.79, +0.60] (n=70) | -0.46 [-1.40, +0.49] (n=70) | -0.20 [-0.61, +0.21] (n=70) | 30/14/26 | -0.25 [-1.01, +0.54] (n=67) | -0.61 [-1.85, +0.60] (n=67) |
| G1-G1s | 67 | -0.13 [-1.03, +0.78] (n=67) | -0.73 [-1.66, +0.12] (n=67) | +0.30 [-0.23, +0.82] (n=67) | +0.12 [-0.75, +1.01] (n=67) | +0.01 [-0.85, +0.90] (n=67) | +0.15 [-0.27, +0.54] (n=67) | 27/16/24 | -0.17 [-1.06, +0.73] (n=64) | +0.11 [-0.80, +1.05] (n=64) |
| G1s-G0 | 68 | -0.06 [-0.96, +0.85] (n=68) | +0.50 [-0.46, +1.40] (n=68) | -0.23 [-0.75, +0.30] (n=68) | -0.44 [-1.65, +0.81] (n=68) | -0.31 [-1.22, +0.62] (n=68) | -0.28 [-0.72, +0.13] (n=68) | 27/13/28 | -0.09 [-1.01, +0.83] (n=65) | -0.46 [-1.71, +0.79] (n=65) |
| G1s-U | 68 | +0.46 [-0.54, +1.43] (n=68) | +0.82 [-0.22, +1.87] (n=68) | -0.26 [-0.73, +0.24] (n=68) | +0.68 [-0.37, +1.76] (n=68) | +0.48 [-0.32, +1.40] (n=68) | +0.13 [-0.50, +0.77] (n=68) | 34/6/28 | +0.49 [-0.51, +1.42] (n=65) | +0.79 [-0.28, +1.89] (n=65) |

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
| later | U | 53 | 11.19 | 8.06 | 2.55 | 1.17 |
| later | S | 38 | 13.21 | 8.95 | 2.45 | 1.26 |
| later | G0 | 50 | 11.48 | 8.2 | 4.28 | 2.4 |
| later | G1 | 50 | 10.96 | 7.7 | 3.06 | 1.64 |
| later | G1s | 47 | 11.62 | 8.53 | 3.57 | 1.79 |

![tips](../../results/phase_2_13/figures/tips.png)

## Transfer: mapped edges and aligned graphs
| arm | alignment | retrieved | instantiated (tool approach exists) | IK-feasible | executed | same mode as source | settled face change |
|---|---|---|---|---|---|---|---|
| G1 | flip | 66 | 50 | 40 | 33 | 11 | 10 |
| G1 | swap | 36 | 29 | 22 | 17 | 8 | 3 |
| G1 | same | 1500 | 1162 | 855 | 740 | 292 | 23 |
| G1s | flip | 372 | 283 | 212 | 180 | 76 | 6 |
| G1s | swap | 384 | 299 | 197 | 175 | 59 | 18 |
| G1s | same | 792 | 590 | 454 | 384 | 135 | 11 |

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

![dna](../../results/phase_2_13/figures/dna.png)
![funnel](../../results/phase_2_13/figures/funnel.png)

## Where the arms spend their decisions, and what the oracle says about those states
| arm | tipping-ease tercile of the visited state | states probed | mean ease | executed of 100 | P(a tipping candidate exists) | tipping branches per state |
|---|---|---|---|---|---|---|
| U | low | 14 | 0.91 | 45.1 | 0.14 | 0.14 |
| U | middle | 14 | 1.0 | 44.2 | 0.21 | 1.43 |
| U | high | 14 | 1.84 | 48.1 | 0.36 | 3.21 |
| S | low | 10 | 0.85 | 50.6 | 0.20 | 0.2 |
| S | middle | 10 | 0.9 | 48.8 | 0.10 | 0.1 |
| S | high | 10 | 1.12 | 48.9 | 0.10 | 3.9 |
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
Branch `nov_5_contact_graph_2_13`, commit 47e5785. Code snapshot used by the jobs: `results/phase_2_13/snap/s1/`. Records `results/phase_2_13/play/<arm>/s<seed>/<ctx>/` (index.json with the decision path, rec_*.json, trace_*.json proposal ledger with the mapped-edge funnel, ticks_*.npz per-tick replay logs, states_*.npz saved decision states, graph.json edge ledger, resource_log.csv). Probes `results/phase_2_13/probe/`. Summary `results/phase_2_13/summary.json`; figures `results/phase_2_13/figures/`; videos `results/phase_2_13/videos/` (copies in `interesting_results/213/`). Resume commands in `HANDOFF_213.md`.
