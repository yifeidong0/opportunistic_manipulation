# Phase 2.13 results — transferable contact-transition graphs

Updated 2026-11-05 22:44 CET. **Status: PARTIAL — play running (10 units, contexts 5–7 of 27 at 22:47); no paired result is final; tables below are partial and change as sessions complete.** Built by `scripts/v213/page213.py` from `results/phase_2_13/summary.json` (commit 8007e74); design frozen 2026-11-05 22:10 CET (`DESIGN_213.json`, sha 4ee16605c2b3). Simulation only (ManiSkill 3 CPU PhysX, xArm7 holding a rigid everyday object as the tool). Phase 2.10b/2.12 numbers are context, never matched evidence.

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
| U · uniform play (Phase 2.10b arm A) | 10 / 1 | 56,000 | 937 | 15.0 | 9.8 | 2.767 | 9.505 | 31 (6/10) | 12 (3) | 2 | 38 | 124/161 | 220.4 | 575 |
| S · frozen state-blind contact atlas (Phase 2.12 Ez) | 6 / 1 | 40,000 | 651 | 16.67 | 9.83 | 2.555 | 10.7 | 11 (2/6) | 6 (2) | 3 | 15 | 107/107 | 204.6 | 641 |
| G0 · graph-frontier play, no source | 11 / 0 | 60,000 | 973 | 15.64 | 9.73 | 3.045 | 9.436 | 19 (5/11) | 12 (3) | 9 | 32 | 133/159 | 229.4 | 575 |
| G1 · graph-frontier play + mapped frozen sources | 10 / 1 | 56,000 | 895 | 14.9 | 8.8 | 2.775 | 9.435 | 24 (5/10) | 7 (2) | 6 | 35 | 114/144 | 227.0 | 579 |
| G1s · same with shuffled sources (control) | 8 / 1 | 48,000 | 764 | 14.88 | 9.75 | 2.531 | 9.381 | 14 (4/8) | 7 (2) | 8 | 25 | 114/126 | 227.5 | 578 |

Anchor determinism (G0, G1, G1s share the code path without a source on A-1-i; must coincide): {"1": {"edges": [225, 225, 225], "nodes": [30, 30, 30], "tool_tips": [1, 1, 1], "identical": true}, "2": {"edges": [187, 187, 187], "nodes": [27, 27, 27], "tool_tips": [8, 8, 8], "identical": true}}.

![coverage](../../results/phase_2_13/figures/coverage.png)

### Paired contrasts (cluster bootstrap over (context, seed), 2,000 resamples, 95 % intervals)
| contrast (paired by context × seed) | n pairs | Δ distinct nodes | Δ distinct transitions | Δ AUC nodes | Δ tool-induced face changes | Δ fixture-assisted | Δ tippable decisions | wins / ties / losses (nodes) | transferred contexts only: Δ nodes | Δ face changes |
|---|---|---|---|---|---|---|---|---|---|---|
| G0-U | 10 | +0.40 [-1.50, +2.10] (n=10) | -0.10 [-1.80, +1.20] (n=10) | -0.23 [-1.79, +1.14] (n=10) | -1.20 [-2.40, -0.30] (n=10) | +0.00 [-1.20, +1.20] (n=10) | -0.30 [-3.00, +1.50] (n=10) | 6/0/4 | +0.75 [-0.62, +2.25] (n=8) | -0.88 [-1.62, -0.25] (n=8) |
| G1-U | 10 | -0.10 [-2.00, +1.50] (n=10) | -1.00 [-2.40, +0.00] (n=10) | -0.07 [-1.57, +1.12] (n=10) | -0.70 [-2.20, +0.70] (n=10) | -0.50 [-1.40, +0.00] (n=10) | -1.00 [-3.70, +1.20] (n=10) | 4/2/4 | +0.12 [-1.38, +1.50] (n=8) | -0.25 [-1.50, +1.12] (n=8) |
| S-U | 6 | +0.67 [-0.50, +1.83] (n=6) | -0.50 [-1.83, +0.83] (n=6) | -0.56 [-2.36, +0.74] (n=6) | -0.67 [-1.83, +0.17] (n=6) | -0.83 [-2.67, +0.33] (n=6) | -1.00 [-2.67, +0.00] (n=6) | 3/1/2 | +1.25 [-0.25, +2.50] (n=4) | +0.00 [-0.75, +0.75] (n=4) |
| G1-G0 | 10 | -0.50 [-2.00, +1.10] (n=10) | -0.90 [-1.90, +0.10] (n=10) | +0.16 [-0.72, +1.39] (n=10) | +0.50 [-0.40, +1.70] (n=10) | -0.50 [-1.30, +0.00] (n=10) | -0.70 [-2.00, +0.10] (n=10) | 4/2/4 | -0.62 [-2.50, +1.38] (n=8) | +0.62 [-0.50, +2.12] (n=8) |
| G1-G1s | 8 | +0.88 [-0.50, +2.62] (n=8) | -0.62 [-2.00, +0.62] (n=8) | +0.93 [-0.03, +2.34] (n=8) | +0.50 [-0.62, +1.88] (n=8) | -0.12 [-0.38, +0.00] (n=8) | -0.88 [-2.38, +0.00] (n=8) | 3/3/2 | +1.17 [-0.83, +3.50] (n=6) | +0.67 [-0.83, +2.67] (n=6) |
| G1s-G0 | 8 | -0.88 [-2.25, +0.50] (n=8) | -0.12 [-1.25, +0.88] (n=8) | -0.37 [-0.79, +0.06] (n=8) | -0.12 [-0.38, +0.00] (n=8) | -0.38 [-1.50, +0.38] (n=8) | +0.00 [+0.00, +0.00] (n=8) | 1/3/4 | -1.17 [-2.83, +0.67] (n=6) | -0.17 [-0.50, +0.00] (n=6) |
| G1s-U | 8 | -0.38 [-2.50, +1.50] (n=8) | -0.38 [-2.25, +1.13] (n=8) | -0.79 [-2.38, +0.45] (n=8) | -1.38 [-2.75, -0.25] (n=8) | -0.50 [-1.62, +0.25] (n=8) | -0.50 [-4.12, +1.88] (n=8) | 4/0/4 | -0.17 [-1.67, +1.17] (n=6) | -1.00 [-2.33, -0.17] (n=6) |

### By factor axis (first-step contexts and the anchor)
| contexts | arm | n | distinct nodes | transitions | tool-induced face changes | fixture-assisted |
|---|---|---|---|---|---|---|
| tool | U | 4 | 9.25 | 5.75 | 0.25 | 0.25 |
| tool | S | 4 | 10.5 | 6.0 | 0.25 | 0.25 |
| tool | G0 | 4 | 10.25 | 5.75 | 0.0 | 0.0 |
| tool | G1 | 4 | 11.0 | 5.5 | 1.25 | 0.0 |
| tool | G1s | 4 | 8.75 | 6.0 | 0.0 | 0.0 |
| object | U | 4 | 13.5 | 9.0 | 4.0 | 0.25 |
| object | G0 | 4 | 14.0 | 10.0 | 2.5 | 1.5 |
| object | G1 | 4 | 12.0 | 8.0 | 2.5 | 0.25 |
| object | G1s | 2 | 13.5 | 10.0 | 2.5 | 0.5 |
| fixture | G0 | 1 | 18.0 | 10.0 | 0.0 | 0.0 |
| anchor | U | 2 | 29.5 | 19.5 | 7.0 | 5.0 |
| anchor | S | 2 | 29.0 | 17.5 | 5.0 | 2.5 |
| anchor | G0 | 2 | 28.5 | 17.0 | 4.5 | 3.0 |
| anchor | G1 | 2 | 28.5 | 17.0 | 4.5 | 3.0 |
| anchor | G1s | 2 | 28.5 | 17.0 | 4.5 | 3.0 |

![tips](../../results/phase_2_13/figures/tips.png)

## Transfer: mapped edges and aligned graphs
| arm | alignment | retrieved | instantiated (tool approach exists) | IK-feasible | executed | same mode as source | settled face change |
|---|---|---|---|---|---|---|---|
| G1 | flip | 24 | 16 | 15 | 13 | 8 | 0 |
| G1 | swap | 34 | 27 | 21 | 16 | 8 | 2 |
| G1 | same | 118 | 83 | 63 | 53 | 20 | 0 |
| G1s | flip | 40 | 33 | 24 | 19 | 12 | 1 |
| G1s | swap | 59 | 46 | 29 | 27 | 9 | 0 |
| G1s | same | 37 | 29 | 22 | 17 | 5 | 2 |

| source → destination (G1, seed 1) | nodes src / dst / shared (Jaccard) | transitions src / dst / shared (Jaccard) | source-only / target-only transitions | mapped edges: retrieved → instantiated → IK → executed → same mode → face change |
|---|---|---|---|---|
| A-1-i → B-1-i | 6 / 6 / 6 (1.0) | 35 / 25 / 21 (0.538) | 14 / 4 | 24 → 14 → 7 → 7 → 4 → 0 |
| A-1-i → A-2-i | 6 / 7 / 5 (0.625) | 35 / 38 / 22 (0.431) | 13 / 16 | 20 → 16 → 12 → 10 → 3 → 0 |

![dna](../../results/phase_2_13/figures/dna.png)
![funnel](../../results/phase_2_13/figures/funnel.png)

## Where the arms spend their decisions, and what the oracle says about those states
| arm | tipping-ease tercile of the visited state | states probed | mean ease | executed of 100 | P(a tipping candidate exists) | tipping branches per state |
|---|---|---|---|---|---|---|
| U | low | 4 | 1.09 | 33.5 | 0.25 | 0.25 |
| U | middle | 4 | 1.11 | 43.2 | 0.25 | 0.25 |
| U | high | 4 | 1.24 | 46.2 | 0.25 | 0.25 |
| S | low | 4 | 1.09 | 51.5 | 0.50 | 0.5 |
| S | middle | 4 | 1.19 | 48.5 | 0.25 | 0.25 |

![ease](../../results/phase_2_13/figures/ease.png)

## Failures and limitations
- Family-level and 8/8/8 / 4/4/4 generalisation were declared but not run in the 12 h; the study is a 3 × 3 × 3 training-family mechanism test with 2 seeds.
- The graph policy uses only geometric tipping ease and its own/mapped edge statistics; the oracle probe is post hoc and never fed back.
- The world model and the planner were not retrained or changed here unless the MPC/WM sections above say otherwise; H3/H4 are untested in that case.
- Every arm shares the generic instantiation loss of Phase 2.12 (about half of the sampled contacts admit no tool approach).

## Reproduction and provenance
Branch `nov_5_contact_graph_2_13`, commit 8007e74. Code snapshot used by the jobs: `results/phase_2_13/snap/s1/`. Records `results/phase_2_13/play/<arm>/s<seed>/<ctx>/` (index.json with the decision path, rec_*.json, trace_*.json proposal ledger with the mapped-edge funnel, ticks_*.npz per-tick replay logs, states_*.npz saved decision states, graph.json edge ledger, resource_log.csv). Probes `results/phase_2_13/probe/`. Summary `results/phase_2_13/summary.json`; figures `results/phase_2_13/figures/`; videos `results/phase_2_13/videos/` (copies in `interesting_results/213/`). Resume commands in `HANDOFF_213.md`.
