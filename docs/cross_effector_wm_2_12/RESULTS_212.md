# Phase 2.12 results: why transfer-guided play did not beat uniform play

Updated 2026-11-05 16:37 CET. Status: Paused 16:36 — preliminary; E2 seeds 3–6 and videos incomplete. Page: https://claude.ai/artifact/Tofb6DNBdeG2ci42Sfj3Xm (built by `python scripts/v212/page212.py`; this file is written by the same script).
A diagnostic study in simulation (ManiSkill 3, xArm7 holding an everyday object as a tool, pushing a box or block on a table, sometimes next to a wall). In Phase 2.10b, play guided by a geometry-aware contact atlas built from other tools (arm E) did not give a better world model or planner for a new tool than uniform play (arm A). Here we follow each candidate contact from what the atlas proposes, through what the new tool can execute, to what physically happens, and we compare the four play strategies on identical scenes. We are not trying to make H1 look better. Page built 2026-11-05 16:37 CET from result files.


## Answer so far
> **Preliminary (16:27 CET): E1 complete (24 states, both tools); E2 seeds 1–2 complete (32 sessions), seeds 3–6 running.**
>
> **1. The atlas does carry a transfer signal, strong for wall contact, weak for tipping (not rubric A).** Ranking the new tool's executed candidates in the same state, the atlas's top-2 for wall contact realised it in 58 % [38, 79] of the 12 wall states (random 0 %, shuffled atlas 8 %; AUC 0.83 [0.74, 0.91]). For tipping: 17 % [4, 31] of 24 states (random 2 %, shuffled 8 %, library 10 %); AUC 0.64 [0.50, 0.77] over the 12 states where both outcomes occur.
>
> **2. Mapping a contact to the new tool is not the main loss.** Of candidates executed with both tools, 969/1,411 (69 %) realised the same mode; when the source tool tipped, the new tool tipped 72/99 (73 %). The new tool instantiated 57 % of the sampled contacts, the source tool 53 %. The sampled contacts that a tool cannot instantiate at all (43 % for the new tool, 47 % for the source tool) are the largest loss;  the atlas's top tip picks fail at that step as often as random picks (25 vs 26 of 48), so end to end only 1 of the atlas's 48 top-2 tip picks tipped.
>
> **3. Tipping is mostly a property of the state.** Only 12 of 24 frozen states had any tipping candidate in their pool of 150 (oracle coverage), and 4 states (the flat box resting on an edge face, pose 2) hold 135 of the 145 tips. In the other states no ranking can find a tip that the primitives cannot produce: a candidate-support limit, not a transfer limit.
>
> **4. In play, the atlas aims at tips where none are possible and crowds out the proposals that do tip (rubric C).** Arm E's tip-targeted contacts: 188 proposed, 137 IK-feasible, 59 labelled, 43 executed, 0 tipped (shuffled control F: 0/55); 42 of E's 43 were executed in decision states where none of the labelled branches tipped. Atlas contacts took 180 of E's 534 branches, displacing the rotation-arc, geometric and coverage proposals that produce uniform play's tips (in tip-offering states A: arc 10/24, geometric 10/21).
>
> **5. No arm differs reliably in rare events yet.** Paired over 8 sessions, E − A tips per session −1.75 [−4.75, −0.12] and settled face changes −2.1 [−6.1, +0.1], but one session (banana, flat box, seed 1: A 17 tips, E 5) carries the difference; the other seven pairs differ by at most one tip. Wall contact rose in D, E and F alike (shares 14 %, 13 %, 14 % vs A 7 %), including the shuffled control, so it is not a transfer effect.
>
Confidence: high for statements 2–3 (complete E1, large counts); moderate for 1 (tip AUC interval touches 0.5); statement 4 is a direct count, its mechanism (displacement) is a hypothesis supported by the source-family counts; statement 5 waits for seeds 3–6.

Unknown: whether more seeds show a consistent E − A difference; why real atlas labels beat shuffled ones for wall contact in E1 but not in play (E realised 15/34 wall targets, F 18/31; a likely cause is that both atlases are re-calibrated online on the new tool's own outcomes); whether a world model trained on E's data would differ (E4 not run).


## Videos
Every video is an exact replay of logged simulator states (joint positions and object pose set tick by tick and rendered; nothing re-simulated). Clips were chosen by rules frozen before any outcome (`DESIGN_212.json`, video_rules). Orange arrow: simulated force of the held tool on the object; green: of the wall on the object, in newtons. The right sidebar gives tool, object, fixture, record id, seed, original tick, the candidate contact, the atlas's most likely mode and its tip probability, and the realised mode (NO CONTACT is stated): in the E1 clips it appears when the branch ends, in the accelerated E2 clips it is named from the start of each branch. Every panel's last frame is held for 1.5 s. Play has no goal, so no goal marker is drawn.


### Full play: the four strategies on identical scenes (E2)
Rendering.


### Same state, same candidate contact, two tools (E1)
Rendering starts when both tools' branches of a state are complete.


## Starting point: the Phase 2.10b H1 result

| arm (new tools banana + sponge, 40k play ticks) | world-model error at 30 ticks (lower is better) | downstream MPC success |
|---|---|---|
| A — uniform feasible contacts | **1.238** | 60/96 (62.5 %) |
| D — Phase 2.10 cross-tool library | 1.293 | **62/96 (64.6 %)** |
| E — geometry-aware contact atlas (H1) | 1.299 | 60/96 (62.5 %) |
| F — atlas with shuffled labels (control) | 1.327 | 41/69 (59.4 %, incomplete panel) |

*Uniform play had the lowest world-model error, the old library the highest complete-panel success, and the shuffled control is on an incomplete panel, so no arm wins every metric. The 2.10b validation set contained no tipped rollout at 30 ticks, so rare tipping was never measured.*

## How the diagnosis works
- **E1, paired contact transfer.** 24 frozen states: the flat wide box (Wrigley) and the edge-pivot wood block (036); banana and sponge as the new tool B; no fixture or one wall; the 3 most probable resting poses. Per state, one pool of 150 candidate contacts (object-frame contact point, approach, push; the same sampler arm E uses) is scored before anything runs by the atlas (E), the shuffled atlas (F), the Phase 2.10 library (D) and a seeded random order. Every candidate is then run from the identical saved state with B and, separately, with a source training tool of similar shape S (large marker for banana, sugar box for sponge), under the unchanged Phase 2.10b play rules.
- Each candidate is followed through **proposed → instantiated (tool-specific waypoints exist) → IK-feasible = executed → contacted → realised mode → settled effect**. Modes (Phase 2.10b `mode_of`, first match wins): **tip** (the object's support face changed: settled tilt ≥ 25°), **fixture** (object touched the wall), **pivot**, **slide**, **none** (touched, barely moved), **no contact**. The best executed outcome in a pool is the **simulator oracle**: privileged, diagnostic only.
- **E2, full play.** The four strategies on identical scenes (scene seeds independent of the arm), 2 tools × 2 scenes × seeds 1–2 (extended to 1–6), 4,000 charged simulator ticks each, with every proposal, IK check, selection and executed branch logged.
- **E3, flipping.** Tip onset (peak tilt ≥ 25°) against settled support-face change, and whether any candidate in the pools achieves it at all (oracle support).
- **E4** (small world-model fine-tune) was to run only if E2 showed a difference in rare-event coverage that a model could learn from; see the decision section.

## E1: does source knowledge rank contacts that work for the new tool?
24 of 24 states complete for the new tool B, 24 with the source tool S too.


| tool | proposed | instantiated | IK-feasible = executed | contacted | tip | fixture | pivot | slide | none | no contact |
|---|---|---|---|---|---|---|---|---|---|---|
| B (new tool) | 3600 | 2045/3600 (57 %) | 1646/3600 (46 %) | 1588 | 145 | 80 | 28 | 1015 | 320 | 58 |
| S (source tool) | 3600 | 1925/3600 (53 %) | 1616/3600 (45 %) | 1567 | 119 | 85 | 24 | 984 | 355 | 49 |

*The funnel over all states. Mode columns count executed candidates. S rows cover only the states where S is complete.*

### Ranking the new tool's executed candidates

| target mode | ranker | top-1 realises the mode | top-2 precision | top-2 of all 150 proposals, end to end | AUC (states with both outcomes) |
|---|---|---|---|---|---|
| tip | atlas (E) | 12 % [0 %, 29 %] (n=24) | 17 % [4 %, 31 %] (n=24) | 2 % [0 %, 6 %] (n=24) | 0.64 [0.50, 0.77] (n=12) |
| tip | shuffled atlas (F) | 12 % [0 %, 25 %] (n=24) | 8 % [0 %, 19 %] (n=24) | 0 % [0 %, 0 %] (n=24) | 0.57 [0.41, 0.71] (n=12) |
| tip | library (D) | 12 % [0 %, 29 %] (n=24) | 10 % [0 %, 23 %] (n=24) | 6 % [0 %, 17 %] (n=24) | 0.55 [0.41, 0.68] (n=12) |
| tip | random | 0 % [0 %, 0 %] (n=24) | 2 % [0 %, 6 %] (n=24) | 0 % [0 %, 0 %] (n=24) | 0.55 [0.40, 0.68] (n=12) |
| fixture | atlas (E) | 58 % [33 %, 83 %] (n=12) | 58 % [38 %, 79 %] (n=12) | 21 % [0 %, 46 %] (n=12) | 0.83 [0.74, 0.91] (n=10) |
| fixture | shuffled atlas (F) | 17 % [0 %, 42 %] (n=12) | 8 % [0 %, 21 %] (n=12) | 0 % [0 %, 0 %] (n=12) | 0.48 [0.38, 0.60] (n=10) |
| fixture | library (D) | 0 % [0 %, 0 %] (n=12) | 12 % [0 %, 25 %] (n=12) | 8 % [0 %, 21 %] (n=12) | 0.58 [0.48, 0.68] (n=10) |
| fixture | random | 0 % [0 %, 0 %] (n=12) | 0 % [0 %, 0 %] (n=12) | 0 % [0 %, 0 %] (n=12) | 0.48 [0.37, 0.59] (n=10) |
| pivot | atlas (E) | 0 % [0 %, 0 %] (n=24) | 0 % [0 %, 0 %] (n=24) | 0 % [0 %, 0 %] (n=24) | 0.52 [0.42, 0.61] (n=15) |
| pivot | shuffled atlas (F) | 4 % [0 %, 12 %] (n=24) | 2 % [0 %, 6 %] (n=24) | 0 % [0 %, 0 %] (n=24) | 0.52 [0.40, 0.65] (n=15) |
| pivot | library (D) | 0 % [0 %, 0 %] (n=24) | 0 % [0 %, 0 %] (n=24) | 0 % [0 %, 0 %] (n=24) | 0.44 [0.33, 0.56] (n=15) |
| pivot | random | 0 % [0 %, 0 %] (n=24) | 2 % [0 %, 6 %] (n=24) | 0 % [0 %, 0 %] (n=24) | 0.62 [0.52, 0.73] (n=15) |
| slide | atlas (E) | 83 % [67 %, 96 %] (n=24) | 79 % [67 %, 90 %] (n=24) | 12 % [4 %, 23 %] (n=24) | 0.63 [0.59, 0.67] (n=24) |
| slide | shuffled atlas (F) | 54 % [33 %, 75 %] (n=24) | 56 % [40 %, 73 %] (n=24) | 29 % [17 %, 42 %] (n=24) | 0.47 [0.43, 0.51] (n=24) |
| slide | library (D) | 58 % [38 %, 79 %] (n=24) | 62 % [48 %, 77 %] (n=24) | 31 % [19 %, 44 %] (n=24) | 0.57 [0.52, 0.63] (n=24) |
| slide | random | 75 % [58 %, 92 %] (n=24) | 69 % [54 %, 81 %] (n=24) | 27 % [17 %, 40 %] (n=24) | 0.52 [0.49, 0.54] (n=24) |

*Mean over states, cluster-bootstrap 95 % interval, n = states where defined. The first three columns are among the B candidates that executed (same feasible set for every ranker); the end-to-end column applies each ranker to all 150 proposals, and a pick the new tool cannot instantiate or reach counts as a miss. Base rates among executed candidates: tip 10 % [2 %, 18 %] (n=24), fixture 8 % [6 %, 12 %] (n=12).*

### Where the top tip picks are lost

| ranker | top-2 tip picks of all 150 proposals (2 per state) | no waypoints for B | IK infeasible | executed: tip | executed: fixture | executed: pivot | executed: slide | executed: none | executed: no contact |
|---|---|---|---|---|---|---|---|---|---|
| atlas | 48 | 25 | 6 | 1 | 1 | 0 | 9 | 4 | 2 |
| shuffled | 48 | 28 | 2 | 0 | 0 | 0 | 12 | 6 | 0 |
| library | 48 | 8 | 11 | 3 | 2 | 0 | 15 | 5 | 4 |
| random | 48 | 26 | 4 | 0 | 0 | 0 | 13 | 3 | 2 |

*Instantiation fails when the held tool's geometry admits no collision-free approach and push for that object-frame contact (tool-specific waypoints). Among executed candidates only, the atlas top-2 tip picks realised: slide 18, none 16, tip 8, no contact 4, fixture 2 (random top-2: slide 33, none 10, no contact 3, pivot 1, tip 1).*

### Is the atlas's tip probability calibrated across states?

| atlas p(tip) range (quintile of executed B candidates) | executed | realised tip |
|---|---|---|
| 0.000–0.000 | 330 | 0/330 (0 %) |
| 0.000–0.000 | 329 | 0/329 (0 %) |
| 0.000–0.027 | 329 | 6/329 (2 %) |
| 0.027–0.090 | 329 | 17/329 (5 %) |
| 0.090–0.875 | 329 | 122/329 (37 %) |

*Pooled over states, so most of this separation is between states (which poses can tip at all), not between contacts within a state; the per-state ranking table above is the within-state test.*

### Where on the object the contact was aimed

| object face of the intended contact (body frame) | executed | mean atlas p(tip) | tip | fixture | slide | none | no contact |
|---|---|---|---|---|---|---|---|
| +x | 274 | 0.092 | 43 | 13 | 142 | 59 | 17 |
| +y | 49 | 0.038 | 2 | 2 | 39 | 3 | 3 |
| +z | 848 | 0.076 | 95 | 55 | 491 | 182 | 25 |
| -x | 165 | 0.030 | 2 | 2 | 114 | 43 | 4 |
| -y | 67 | 0.036 | 2 | 2 | 50 | 12 | 1 |
| -z | 243 | 0.040 | 1 | 6 | 179 | 49 | 8 |

*Contact-location table for the new tool's executed candidates, all states pooled: the atlas's predicted tip score and the true outcomes by face.*
**Intended versus realised contact.** The atlas scores the sampled contact point, but the tool first touches the object elsewhere: median distance from the sampled point to the first tool–object contact (force > 0.5 N), in the object frame, 3.2 cm for B (n=1577) and 4.0 cm for S (n=1556); between S's and B's first contact for the same candidate 2.6 cm (n=1336). Objects are 5–23 cm across.


### Does the same contact do the same thing with the other tool?

| source tool S realised ↓ / new tool B realised → | tip | fixture | pivot | slide | none | no contact |
|---|---|---|---|---|---|---|
| tip | 72 | 2 | 1 | 11 | 1 | 12 |
| fixture | 2 | 43 | 1 | 20 | 5 | 0 |
| pivot | 2 | 1 | 4 | 10 | 4 | 0 |
| slide | 12 | 16 | 18 | 670 | 129 | 6 |
| none | 12 | 4 | 2 | 146 | 159 | 8 |
| no contact | 12 | 0 | 0 | 1 | 4 | 21 |

*Candidates executed with both tools. Same mode: 969/1411 (69 %). Given S tipped, B tipped 72/99 (73 %); given S used the wall, B did 43/71 (61 %).*

### Per state: what the whole pool can do (oracle support)

| state | B executed | B modes | S executed | S modes |
|---|---|---|---|---|
| Wrigley_banana_none_p0 | 71 | slide 53, none 12, pivot 5, tip 1 | 78 | slide 57, none 16, no contact 3, pivot 2 |
| Wrigley_banana_none_p1 | 73 | slide 64, none 7, no contact 2 | 78 | slide 59, none 16, no contact 2, pivot 1 |
| Wrigley_banana_none_p2 | 41 | tip 24, slide 10, none 4, no contact 2, pivot 1 | 59 | tip 34, slide 12, no contact 6, none 6, pivot 1 |
| Wrigley_banana_wall_p0 | 73 | slide 48, none 19, fixture 4, no contact 1, pivot 1 | 82 | slide 48, none 28, fixture 3, pivot 2, no contact 1 |
| Wrigley_banana_wall_p1 | 75 | slide 41, none 28, no contact 6 | 85 | slide 48, none 35, no contact 2 |
| Wrigley_banana_wall_p2 | 55 | tip 35, none 6, no contact 6, slide 4, fixture 4 | 69 | tip 39, slide 11, no contact 8, none 5, fixture 5, pivot 1 |
| Wrigley_sponge_none_p0 | 64 | slide 35, none 29 | 60 | slide 31, none 29 |
| Wrigley_sponge_none_p1 | 77 | slide 57, none 19, no contact 1 | 74 | slide 55, none 18, no contact 1 |
| Wrigley_sponge_none_p2 | 61 | tip 31, slide 18, no contact 10, none 2 | 41 | tip 26, slide 10, no contact 3, none 2 |
| Wrigley_sponge_wall_p0 | 95 | slide 54, none 26, fixture 13, pivot 2 | 90 | slide 49, none 20, fixture 18, pivot 3 |
| Wrigley_sponge_wall_p1 | 102 | slide 71, none 15, fixture 15, tip 1 | 100 | slide 74, none 17, fixture 9 |
| Wrigley_sponge_wall_p2 | 109 | tip 45, slide 21, none 19, fixture 15, no contact 7, pivot 2 | 80 | none 22, slide 18, tip 17, fixture 12, no contact 8, pivot 3 |
| 036_banana_none_p0 | 49 | slide 33, none 13, pivot 2, no contact 1 | 73 | slide 60, none 10, pivot 2, tip 1 |
| 036_banana_none_p1 | 56 | slide 40, none 9, pivot 5, no contact 2 | 73 | slide 57, none 14, pivot 1, no contact 1 |
| 036_banana_none_p2 | 56 | slide 43, none 8, no contact 3, tip 1, pivot 1 | 67 | slide 55, none 11, no contact 1 |
| 036_banana_wall_p0 | 48 | slide 27, none 11, no contact 6, fixture 4 | 70 | slide 42, fixture 11, none 8, no contact 7, pivot 1, tip 1 |
| 036_banana_wall_p1 | 60 | slide 46, none 11, pivot 2, no contact 1 | 75 | slide 59, none 9, fixture 4, pivot 2, no contact 1 |
| 036_banana_wall_p2 | 63 | slide 42, none 14, fixture 4, tip 1, no contact 1, pivot 1 | 74 | slide 47, none 16, fixture 9, pivot 1, no contact 1 |
| 036_sponge_none_p0 | 69 | slide 57, none 7, pivot 2, tip 2, no contact 1 | 49 | slide 38, none 9, no contact 1, tip 1 |
| 036_sponge_none_p1 | 76 | slide 50, none 24, pivot 1, tip 1 | 59 | slide 38, none 20, pivot 1 |
| 036_sponge_none_p2 | 71 | slide 64, none 5, pivot 1, no contact 1 | 40 | slide 33, none 7 |
| 036_sponge_wall_p0 | 75 | slide 54, none 12, no contact 3, fixture 3, tip 2, pivot 1 | 59 | slide 37, none 16, pivot 3, no contact 2, fixture 1 |
| 036_sponge_wall_p1 | 69 | slide 40, none 14, fixture 11, no contact 3, tip 1 | 42 | slide 22, none 12, fixture 7, no contact 1 |
| 036_sponge_wall_p2 | 58 | slide 43, fixture 7, none 6, pivot 1, no contact 1 | 39 | slide 24, none 9, fixture 6 |

*States with at least one executed B candidate realising the mode (oracle coverage over the 150-candidate pool): tip 50 % [29 %, 71 %] (n=24), fixture 83 % [58 %, 100 %] (n=12), pivot 62 % [42 %, 79 %] (n=24).*

## E2: what each play strategy actually does
52 of 96 sessions complete (seeds 1–2 as designed, seeds 3–6 added at 16:25 before any of their outcomes; 4,000 charged ticks each; every labelled branch counts, counterfactual branches included).


| arm | sessions | branches | unique (mode × contact face × approach) per 1k ticks | no contact | same bin as previous branch | ticks above 45 N per 1k | tip onsets | settled face changes | realised modes |
|---|---|---|---|---|---|---|---|---|---|
| A — uniform feasible contacts | 14 | 942 | 4.619 | 5 % | 22 % | 204.543 | 50 | 41 | slide 59 %, none 22 %, fixture 9 %, no contact 5 %, tip 4 %, pivot 1 % |
| D — Phase 2.10 cross-tool library | 13 | 842 | 4.681 | 4 % | 20 % | 198.623 | 46 | 35 | slide 56 %, none 23 %, fixture 12 %, no contact 4 %, tip 4 %, pivot 1 % |
| E — geometry-aware contact atlas (H1) | 13 | 885 | 5.198 | 6 % | 19 % | 197.931 | 41 | 33 | slide 59 %, none 20 %, fixture 11 %, no contact 6 %, tip 3 %, pivot 1 % |
| F — atlas with shuffled labels (control) | 12 | 823 | 5.054 | 4 % | 20 % | 209.042 | 33 | 25 | slide 56 %, none 25 %, fixture 11 %, no contact 4 %, tip 2 %, pivot 2 % |

| contrast (same tool, scene, seed) | Δ settled face changes per session | Δ tips per session | Δ unique bins per 1k ticks | sessions better / equal / worse (settled) |
|---|---|---|---|---|
| D − A | -0.38 [-2.31, +1.08] (n=13) | -0.15 [-1.54, +1.00] (n=13) | +0.23 [-0.27, +0.77] (n=13) | 5/4/4 |
| E − A | -0.54 [-3.69, +2.46] (n=13) | -0.38 [-2.85, +2.38] (n=13) | +0.75 [+0.25, +1.22] (n=13) | 3/5/5 |
| F − A | -1.17 [-3.33, +0.33] (n=12) | -1.00 [-2.42, +0.00] (n=12) | +0.74 [+0.38, +1.09] (n=12) | 3/5/4 |

*Paired by session; mean difference with a bootstrap 95 % interval over the paired sessions.*

### What happened to the atlas's targeted contacts during play

| arm | atlas target mode | proposed | IK-feasible | selected for labelling | executed within budget | realised the target |
|---|---|---|---|---|---|---|
| E — geometry-aware contact atlas (H1) | tip | 308 | 228 | 98 | 74 | 2/74 (3 %) |
| E — geometry-aware contact atlas (H1) | pivot | 306 | 215 | 106 | 78 | 3/78 (4 %) |
| E — geometry-aware contact atlas (H1) | fixture | 144 | 100 | 63 | 46 | 21/46 (46 %) |
| E — geometry-aware contact atlas (H1) | slide | 306 | 191 | 145 | 104 | 83/104 (80 %) |
| F — atlas with shuffled labels (control) | tip | 284 | 182 | 102 | 80 | 0/80 (0 %) |
| F — atlas with shuffled labels (control) | pivot | 279 | 186 | 97 | 77 | 2/77 (3 %) |
| F — atlas with shuffled labels (control) | fixture | 115 | 74 | 43 | 37 | 20/37 (54 %) |
| F — atlas with shuffled labels (control) | slide | 276 | 188 | 94 | 70 | 38/70 (54 %) |

*Arm E puts the atlas's top-2 contacts per target mode first in each decision's pool; the label set then takes 2 random, 2 by model disagreement, 2 by the atlas transfer score, the rest by novelty, plus a fixture floor.*

| arm | atlas target mode | realised, first 2,000 ticks | realised, last 2,000 ticks |
|---|---|---|---|
| E — geometry-aware contact atlas (H1) | tip | 2/39 (5 %) | 0/35 (0 %) |
| E — geometry-aware contact atlas (H1) | pivot | 2/41 (5 %) | 1/37 (3 %) |
| E — geometry-aware contact atlas (H1) | fixture | 11/25 (44 %) | 10/21 (48 %) |
| E — geometry-aware contact atlas (H1) | slide | 46/55 (84 %) | 37/49 (76 %) |
| F — atlas with shuffled labels (control) | tip | 0/39 (0 %) | 0/41 (0 %) |
| F — atlas with shuffled labels (control) | pivot | 1/32 (3 %) | 1/45 (2 %) |
| F — atlas with shuffled labels (control) | fixture | 5/14 (36 %) | 15/23 (65 %) |
| F — atlas with shuffled labels (control) | slide | 19/38 (50 %) | 19/32 (59 %) |

*Both play atlases are re-calibrated online on the new tool's own outcomes (each labelled branch is added to a B-local atlas with weight 3), so the shuffled control stops being a no-transfer control as play goes on. Early versus late targeted contacts show how fast that happens.*

### Tips are a property of the state: which decisions offered one

| arm | decision states with at least one tipping branch | tip rate of each proposal family in those states (tips / branches) |
|---|---|---|
| A — uniform feasible contacts | 14/131 (11 %) | arc 16/42; cov 5/16; geo 10/23; rise 3/19 · atlas picks made in states where no labelled branch tipped:  |
| D — Phase 2.10 cross-tool library | 12/117 (10 %) | arc 11/22; cov 4/22; geo 4/11; lib 7/15; rise 5/22 · atlas picks made in states where no labelled branch tipped:  |
| E — geometry-aware contact atlas (H1) | 12/120 (10 %) | arc 13/30; atlas:fixture 1/5; atlas:pivot 1/7; atlas:slide 1/7; atlas:tip 2/5; geo 6/18; rise 4/22 · atlas picks made in states where no labelled branch tipped: atlas:fixture 41, atlas:pivot 71, atlas:slide 97, atlas:tip 69 |
| F — atlas with shuffled labels (control) | 8/116 (7 %) | arc 8/19; atlas:fixture 0/2; atlas:pivot 1/2; atlas:slide 2/5; atlas:tip 0/4; cov 0/5; geo 7/17; rise 2/8 · atlas picks made in states where no labelled branch tipped: atlas:fixture 35, atlas:pivot 75, atlas:slide 65, atlas:tip 76 |

*A decision state offers a tip if any of its labelled branches tipped (a lower bound on availability). Proposal families: arc (rotation arcs), geo (geometric), cov (coverage), rise, lib (D library), atlas:<target mode>.*
**Identical start states.** At decision 0 of a scene the state is identical for all four arms (arm-independent scene seeds). Over 24 such states, tips among the labelled branches: A 11 (in 3 states), D 17 (in 4 states), E 9 (in 4 states), F 10 (in 3 states).


### Discovery curves

(Discovery-curve figure on the page; per-session curves in `results/phase_2_12/e2_summary.json`.)

## E3: flipping — tip onset versus a settled face change

| where | executed branches | tip onset (peak tilt ≥ 25°) | settled face change | onset that fell back |
|---|---|---|---|---|
| E1 pools, new tool B | 1646 | 183 | 169 | 14 |
| E1 pools, source tool S | 1616 | 154 | 142 | 12 |
| E2 play, A — uniform feasible contacts | 942 | 50 | 41 | 9 |
| E2 play, D — Phase 2.10 cross-tool library | 842 | 46 | 35 | 11 |
| E2 play, E — geometry-aware contact atlas (H1) | 885 | 41 | 33 | 8 |
| E2 play, F — atlas with shuffled labels (control) | 823 | 33 | 25 | 8 |

## Reproduction and provenance
Branch `nov_5_h1_diagnosis_2_12`. Design `results/phase_2_12/DESIGN_212.json` (frozen 15:58 before any outcome; copy in `docs/cross_effector_wm_2_12/`). Code `src/opportunistic_play/diag212/lab.py`, `scripts/v212/` (e1_run212, e2_play212, e1_analyze212, e2_analyze212, video212, page212). Records `results/phase_2_12/e1/<state>/` (pool.json, branches_B/S.json, traj_B/S.npz) and `results/phase_2_12/e2/<arm>/<tool>/<scene>/s<seed>/ds/` (rec, trace, ticks per scene). Summaries `results/phase_2_12/e1_summary.json`, `e2_summary.json`. Decisions, run log, failures and handoff in `docs/cross_effector_wm_2_12/`. Videos copied to `interesting_results/212/`. Simulator: ManiSkill 3 CPU physics; contact forces are simulated impulses converted to newtons.

