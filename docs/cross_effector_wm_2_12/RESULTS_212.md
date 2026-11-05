# Phase 2.12 results: why transfer-guided play did not beat uniform play

Updated 2026-11-05 17:45 CET. Status: Complete for E1–E3 and the frozen-atlas test; E4 dropped by rule. Page: https://claude.ai/artifact/Tofb6DNBdeG2ci42Sfj3Xm (built by `python scripts/v212/page212.py`; this file is written by the same script).
A diagnostic study in simulation (ManiSkill 3, xArm7 holding an everyday object as a tool, pushing a box or block on a table, sometimes next to a wall). In Phase 2.10b, play guided by a geometry-aware contact atlas built from other tools (arm E) did not give a better world model or planner for a new tool than uniform play (arm A). Here we follow each candidate contact from what the atlas proposes, through what the new tool can execute, to what physically happens, and we compare the four play strategies on identical scenes. We are not trying to make H1 look better. Page built 2026-11-05 17:45 CET from result files.


## Answer so far
> **Status (17:45 CET): E1, E2 (24 paired sessions per arm) and a frozen-atlas mechanism test are complete; E3 is analysed from their records; E4 was dropped by its own rule.** Verdict: mainly **C** (useful contacts, wrong states), with a generic instantiation loss (**B**, not transfer-specific) and a candidate-support limit for tipping. Not **A**: the transfer signal is real.
>
> **1. The atlas's ranking transfers to the new tool.** Among the new tool's executed candidates in states where the mode is possible at all, the atlas's top-2 realised wall contact in 70 % [55, 85] of 10 states (shuffled labels 10 %, random 0 %) and tipping in 33 % [13, 54] of 12 states (random 4 %, shuffled 17 %, old library 21 %). For tipping, real labels do not separate from shuffled ones.
>
> **2. Moving a contact to another tool is not the bottleneck.** When the source tool tipped the object with a contact, the new tool tipped it with the same contact 72 of 99 times; overall the realised mode agreed in 969 of 1,411 paired candidates. The large loss is generic: 43 % of sampled contacts admit no approach for the new tool (47 % for the source tool), and the atlas's top tip picks are lost there as often as random picks (25 vs 26 of 48), so end to end 1 of its 48 top-2 tip picks tipped.
>
> **3. Tipping is limited by the state, not by the choice of contact.** Only 12 of 24 frozen states had any tipping candidate in their pool of 150, and the four states with the flat box standing on an edge hold 135 of the 145 tips; there the box is near its tipping limit (24 of the new tool's face changes happened without any tool contact; they are counted as no contact).
>
> **4. In play, the atlas aims at tips in states that cannot tip (rubric C).** Arm E executed 133 tip-targeted contacts over 24 sessions and 8 tipped; 122 of the 133 were executed in decision states where none of the labelled branches tipped, and in the 11 tip-offering ones 8 tipped. Only 11–13 % of decision states offered a tip in any arm (A 31/233, D 28/214, E 26/227, F 28/227).
>
> **5. Online re-calibration erases the transfer signal and turns the shuffled control into a second copy of E.** With the atlas frozen during play, real labels realised their wall-contact targets 25/37 times against 6/22 for shuffled labels (+42 points [+24, +58], 8 paired sessions; pre-registered threshold 20 points). With the 2.10b online update (each new-tool outcome added with weight 3), E realised 15/34 and F 18/31 on the same sessions (−15 points [−33, −4]). The 2.10b E-versus-F contrast was therefore not a clean test of transfer.
>
> **6. No play strategy produces more rare events than uniform play.** Paired over 24 sessions (2 tools × 2 scenes × 6 seeds, 4,000 ticks each), E − A tips per session −0.1 [−2.1, +1.8], settled face changes −0.5 [−2.8, +1.6]; D and F likewise include zero. E and shuffled F both find more distinct (mode × contact face × approach) bins than A (+0.63 [+0.24, +0.98] and +0.54 [+0.17, +0.86] per 1,000 ticks), so the diversity gain does not come from transferred knowledge. The difference seen with seeds 1–2 alone came from a single session.
>
Confidence: high for 2, 3, 4 and 6 (complete records, counts with denominators, 24 paired sessions); moderate for 1 (tip intervals are wide, 12 states) and 5 (8 paired sessions, frozen arms run once per seed). Mechanisms behind 4 and 5 (state-blind targeting; B-local events outweighing the source atlas) are hypotheses consistent with the counts, not separately manipulated beyond the frozen-atlas test.

Still unknown: whether a world model trained on frozen-atlas play differs from uniform play (E4 not run: no arm increased rare events, so there was no contrast to learn from); whether state-aware targeting (aim at tips only where the state can tip, or first move the object into such a state) would raise rare-event yield; whether the results hold for objects other than the flat box and the wood block.


## Videos
Every video is an exact replay of logged simulator states (joint positions and object pose set tick by tick and rendered; nothing re-simulated). Clips were chosen by rules frozen before any outcome (`DESIGN_212.json`, video_rules). Orange arrow: simulated force of the held tool on the object; green: of the wall on the object, in newtons. The right sidebar gives tool, object, fixture, record id, seed, original tick, the candidate contact, the atlas's most likely mode and its tip probability, and the realised mode (NO CONTACT is stated): in the E1 clips it appears when the branch ends, in the accelerated E2 clips it is named from the start of each branch. Every panel's last frame is held for 1.5 s. Play has no goal, so no goal marker is drawn.


### Full play: the four strategies on identical scenes (E2)
- video `assets/e2_banana_flat_nofix_s1.mp4` (copy in `interesting_results/212/`): New tool banana, flat wide box (Wrigley), no fixture, seed 1. 2 × 2: A uniform (top left), D old library, E atlas (H1), F shuffled atlas. Each panel replays every labelled branch in the order it was charged, counterfactual branches included, so all four use the same 4,000 simulator ticks; uncut, 4× real time, original tick shown. The bar under each panel is the realised mode of every branch (red tip, green fixture, purple pivot, blue slide, grey none, white no contact). Counted in this session: A: 17 tips, 0 fixture contacts, 70 branches; D: 10 tips, 0 fixture contacts, 61 branches; E: 5 tips, 0 fixture contacts, 62 branches; F: 9 tips, 0 fixture contacts, 60 branches.
- video `assets/e2_banana_pivot_wall_s1.mp4` (copy in `interesting_results/212/`): New tool banana, wood block next to one wall, seed 1. 2 × 2: A uniform (top left), D old library, E atlas (H1), F shuffled atlas. Each panel replays every labelled branch in the order it was charged, counterfactual branches included, so all four use the same 4,000 simulator ticks; uncut, 4× real time, original tick shown. The bar under each panel is the realised mode of every branch (red tip, green fixture, purple pivot, blue slide, grey none, white no contact). Counted in this session: A: 1 tips, 7 fixture contacts, 72 branches; D: 1 tips, 19 fixture contacts, 65 branches; E: 1 tips, 5 fixture contacts, 75 branches; F: 1 tips, 22 fixture contacts, 76 branches.
- video `assets/e2_sponge_flat_nofix_s1.mp4` (copy in `interesting_results/212/`): New tool sponge, flat wide box (Wrigley), no fixture, seed 1. 2 × 2: A uniform (top left), D old library, E atlas (H1), F shuffled atlas. Each panel replays every labelled branch in the order it was charged, counterfactual branches included, so all four use the same 4,000 simulator ticks; uncut, 4× real time, original tick shown. The bar under each panel is the realised mode of every branch (red tip, green fixture, purple pivot, blue slide, grey none, white no contact). Counted in this session: A: 3 tips, 0 fixture contacts, 60 branches; D: 6 tips, 0 fixture contacts, 65 branches; E: 3 tips, 0 fixture contacts, 69 branches; F: 3 tips, 0 fixture contacts, 66 branches.
- video `assets/e2_sponge_pivot_wall_s1.mp4` (copy in `interesting_results/212/`): New tool sponge, wood block next to one wall, seed 1. 2 × 2: A uniform (top left), D old library, E atlas (H1), F shuffled atlas. Each panel replays every labelled branch in the order it was charged, counterfactual branches included, so all four use the same 4,000 simulator ticks; uncut, 4× real time, original tick shown. The bar under each panel is the realised mode of every branch (red tip, green fixture, purple pivot, blue slide, grey none, white no contact). Counted in this session: A: 2 tips, 16 fixture contacts, 70 branches; D: 1 tips, 21 fixture contacts, 60 branches; E: 1 tips, 32 fixture contacts, 71 branches; F: 0 tips, 28 fixture contacts, 84 branches.

### Same state, same candidate contact, two tools (E1)
24 of 24 frozen states rendered. Each is a 2 × 3 at 0.6× real time: a card with the state and its whole pool's outcomes; the source tool's branch with the highest settled tilt; the **same candidate executed with the new tool**; the new tool's atlas top-1 for tip among executed candidates (slide where the atlas gives tip no mass); a seeded random executed candidate; and the new tool's best outcome in the pool (privileged oracle). Shorter panels hold their last frame.


**Flat box (Wrigley), banana as the new tool: 6 states**

- video `assets/e1_Wrigley_banana_none_p0.mp4` (copy in `interesting_results/212/`): Wrigley_banana_none_p0: Wrigley, pose 0, no fixture, new tool banana vs source large_marker. Realised: source best slide; same candidate with the new tool slide; atlas top slide pick slide; random slide; oracle tip.
- video `assets/e1_Wrigley_banana_none_p1.mp4` (copy in `interesting_results/212/`): Wrigley_banana_none_p1: Wrigley, pose 1, no fixture, new tool banana vs source large_marker. Realised: source best slide; same candidate with the new tool slide; atlas top slide pick slide; random slide; oracle slide.
- video `assets/e1_Wrigley_banana_none_p2.mp4` (copy in `interesting_results/212/`): Wrigley_banana_none_p2: Wrigley, pose 2, no fixture, new tool banana vs source large_marker. Realised: source best tip; same candidate with the new tool not executable by the new tool; atlas top tip pick tip; random slide; oracle tip.
- video `assets/e1_Wrigley_banana_wall_p0.mp4` (copy in `interesting_results/212/`): Wrigley_banana_wall_p0: Wrigley, pose 0, one wall, new tool banana vs source large_marker. Realised: source best none; same candidate with the new tool none; atlas top slide pick slide; random none; oracle none.
- video `assets/e1_Wrigley_banana_wall_p1.mp4` (copy in `interesting_results/212/`): Wrigley_banana_wall_p1: Wrigley, pose 1, one wall, new tool banana vs source large_marker. Realised: source best slide; same candidate with the new tool slide; atlas top slide pick no contact; random slide; oracle slide.
- video `assets/e1_Wrigley_banana_wall_p2.mp4` (copy in `interesting_results/212/`): Wrigley_banana_wall_p2: Wrigley, pose 2, one wall, new tool banana vs source large_marker. Realised: source best tip; same candidate with the new tool tip; atlas top tip pick tip; random tip; oracle tip.

**Flat box (Wrigley), sponge as the new tool: 6 states**

- video `assets/e1_Wrigley_sponge_none_p0.mp4` (copy in `interesting_results/212/`): Wrigley_sponge_none_p0: Wrigley, pose 0, no fixture, new tool sponge vs source sugar_box. Realised: source best slide; same candidate with the new tool slide; atlas top slide pick slide; random none; oracle none.
- video `assets/e1_Wrigley_sponge_none_p1.mp4` (copy in `interesting_results/212/`): Wrigley_sponge_none_p1: Wrigley, pose 1, no fixture, new tool sponge vs source sugar_box. Realised: source best slide; same candidate with the new tool slide; atlas top slide pick slide; random slide; oracle slide.
- video `assets/e1_Wrigley_sponge_none_p2.mp4` (copy in `interesting_results/212/`): Wrigley_sponge_none_p2: Wrigley, pose 2, no fixture, new tool sponge vs source sugar_box. Realised: source best tip; same candidate with the new tool tip; atlas top tip pick no contact; random tip; oracle tip.
- video `assets/e1_Wrigley_sponge_wall_p0.mp4` (copy in `interesting_results/212/`): Wrigley_sponge_wall_p0: Wrigley, pose 0, one wall, new tool sponge vs source sugar_box. Realised: source best slide; same candidate with the new tool none; atlas top tip pick none; random slide; oracle fixture.
- video `assets/e1_Wrigley_sponge_wall_p1.mp4` (copy in `interesting_results/212/`): Wrigley_sponge_wall_p1: Wrigley, pose 1, one wall, new tool sponge vs source sugar_box. Realised: source best slide; same candidate with the new tool slide; atlas top tip pick slide; random none; oracle tip.
- video `assets/e1_Wrigley_sponge_wall_p2.mp4` (copy in `interesting_results/212/`): Wrigley_sponge_wall_p2: Wrigley, pose 2, one wall, new tool sponge vs source sugar_box. Realised: source best tip; same candidate with the new tool none; atlas top tip pick tip; random tip; oracle tip.

**Wood block (036), banana as the new tool: 6 states**

- video `assets/e1_036_banana_none_p0.mp4` (copy in `interesting_results/212/`): 036_banana_none_p0: 036, pose 0, no fixture, new tool banana vs source large_marker. Realised: source best tip; same candidate with the new tool slide; atlas top tip pick none; random slide; oracle slide.
- video `assets/e1_036_banana_none_p1.mp4` (copy in `interesting_results/212/`): 036_banana_none_p1: 036, pose 1, no fixture, new tool banana vs source large_marker. Realised: source best slide; same candidate with the new tool slide; atlas top tip pick none; random slide; oracle slide.
- video `assets/e1_036_banana_none_p2.mp4` (copy in `interesting_results/212/`): 036_banana_none_p2: 036, pose 2, no fixture, new tool banana vs source large_marker. Realised: source best slide; same candidate with the new tool slide; atlas top tip pick slide; random slide; oracle tip.
- video `assets/e1_036_banana_wall_p0.mp4` (copy in `interesting_results/212/`): 036_banana_wall_p0: 036, pose 0, one wall, new tool banana vs source large_marker. Realised: source best tip; same candidate with the new tool slide; atlas top tip pick slide; random none; oracle no contact.
- video `assets/e1_036_banana_wall_p1.mp4` (copy in `interesting_results/212/`): 036_banana_wall_p1: 036, pose 1, one wall, new tool banana vs source large_marker. Realised: source best slide; same candidate with the new tool slide; atlas top tip pick slide; random slide; oracle slide.
- video `assets/e1_036_banana_wall_p2.mp4` (copy in `interesting_results/212/`): 036_banana_wall_p2: 036, pose 2, one wall, new tool banana vs source large_marker. Realised: source best none; same candidate with the new tool none; atlas top tip pick slide; random slide; oracle tip.

**Wood block (036), sponge as the new tool: 6 states**

- video `assets/e1_036_sponge_none_p0.mp4` (copy in `interesting_results/212/`): 036_sponge_none_p0: 036, pose 0, no fixture, new tool sponge vs source sugar_box. Realised: source best tip; same candidate with the new tool tip; atlas top tip pick slide; random slide; oracle tip.
- video `assets/e1_036_sponge_none_p1.mp4` (copy in `interesting_results/212/`): 036_sponge_none_p1: 036, pose 1, no fixture, new tool sponge vs source sugar_box. Realised: source best slide; same candidate with the new tool none; atlas top tip pick none; random none; oracle tip.
- video `assets/e1_036_sponge_none_p2.mp4` (copy in `interesting_results/212/`): 036_sponge_none_p2: 036, pose 2, no fixture, new tool sponge vs source sugar_box. Realised: source best slide; same candidate with the new tool none; atlas top tip pick slide; random slide; oracle none.
- video `assets/e1_036_sponge_wall_p0.mp4` (copy in `interesting_results/212/`): 036_sponge_wall_p0: 036, pose 0, one wall, new tool sponge vs source sugar_box. Realised: source best pivot; same candidate with the new tool slide; atlas top tip pick no contact; random slide; oracle tip.
- video `assets/e1_036_sponge_wall_p1.mp4` (copy in `interesting_results/212/`): 036_sponge_wall_p1: 036, pose 1, one wall, new tool sponge vs source sugar_box. Realised: source best slide; same candidate with the new tool none; atlas top tip pick fixture; random slide; oracle tip.
- video `assets/e1_036_sponge_wall_p2.mp4` (copy in `interesting_results/212/`): 036_sponge_wall_p2: 036, pose 2, one wall, new tool sponge vs source sugar_box. Realised: source best none; same candidate with the new tool slide; atlas top tip pick fixture; random slide; oracle none.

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

| target mode | ranker | top-1 realises the mode | top-2 precision | top-2 of all 150, end to end |
|---|---|---|---|---|
| tip | atlas | 25 % [0 %, 50 %] (n=12) | 33 % [12 %, 54 %] (n=12) | 4 % [0 %, 12 %] (n=12) |
| tip | shuffled | 25 % [0 %, 50 %] (n=12) | 17 % [0 %, 38 %] (n=12) | 0 % [0 %, 0 %] (n=12) |
| tip | library | 25 % [0 %, 50 %] (n=12) | 21 % [0 %, 46 %] (n=12) | 12 % [0 %, 33 %] (n=12) |
| tip | random | 0 % [0 %, 0 %] (n=12) | 4 % [0 %, 12 %] (n=12) | 0 % [0 %, 0 %] (n=12) |
| fixture | atlas | 70 % [40 %, 90 %] (n=10) | 70 % [55 %, 85 %] (n=10) | 25 % [0 %, 50 %] (n=10) |
| fixture | shuffled | 20 % [0 %, 50 %] (n=10) | 10 % [0 %, 25 %] (n=10) | 0 % [0 %, 0 %] (n=10) |
| fixture | library | 0 % [0 %, 0 %] (n=10) | 15 % [5 %, 30 %] (n=10) | 10 % [0 %, 25 %] (n=10) |
| fixture | random | 0 % [0 %, 0 %] (n=10) | 0 % [0 %, 0 %] (n=10) | 0 % [0 %, 0 %] (n=10) |

*The same ranking restricted to states whose pool contains at least one executed new-tool candidate realising the mode (the simulator oracle says the mode is possible there).*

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
112 of 96 sessions complete (seeds 1–2 as designed, seeds 3–6 added at 16:25 before any of their outcomes; 4,000 charged ticks each; every labelled branch counts, counterfactual branches included).


| arm | sessions | branches | unique (mode × contact face × approach) per 1k ticks | no contact | same bin as previous branch | ticks above 45 N per 1k | tip onsets | settled face changes | realised modes |
|---|---|---|---|---|---|---|---|---|---|
| A — uniform feasible contacts | 24 | 1695 | 4.834 | 5 % | 22 % | 198.446 | 114 | 100 | slide 59 %, none 21 %, fixture 10 %, tip 5 %, no contact 5 %, pivot 1 % |
| D — Phase 2.10 cross-tool library | 24 | 1569 | 4.844 | 5 % | 21 % | 193.917 | 116 | 102 | slide 51 %, none 23 %, fixture 15 %, tip 5 %, no contact 5 %, pivot 1 % |
| E — geometry-aware contact atlas (H1) | 24 | 1678 | 5.465 | 6 % | 18 % | 187.933 | 102 | 89 | slide 57 %, none 20 %, fixture 12 %, no contact 6 %, tip 5 %, pivot 1 % |
| F — atlas with shuffled labels (control) | 24 | 1655 | 5.372 | 4 % | 19 % | 201.221 | 94 | 73 | slide 55 %, none 22 %, fixture 12 %, tip 4 %, no contact 4 %, pivot 2 % |
| E, atlas frozen (no online update; diagnostic) | 8 | 533 | 4.771 | 8 % | 18 % | 184.537 | 16 | 14 | slide 56 %, none 19 %, fixture 15 %, no contact 8 %, tip 2 %, pivot 1 % |
| F, atlas frozen (no online update; diagnostic) | 8 | 530 | 5.286 | 4 % | 20 % | 203.225 | 19 | 15 | slide 56 %, none 23 %, fixture 13 %, no contact 4 %, tip 2 %, pivot 1 % |

| contrast (same tool, scene, seed) | Δ settled face changes per session | Δ tips per session | Δ unique bins per 1k ticks | sessions better / equal / worse (settled) |
|---|---|---|---|---|
| D − A | +0.08 [-1.75, +1.67] (n=24) | +0.00 [-1.50, +1.38] (n=24) | +0.01 [-0.30, +0.36] (n=24) | 10/7/7 |
| E − A | -0.46 [-2.79, +1.62] (n=24) | -0.12 [-2.08, +1.79] (n=24) | +0.63 [+0.24, +0.98] (n=24) | 9/8/7 |
| F − A | -1.12 [-2.79, +0.21] (n=24) | -0.83 [-2.08, +0.21] (n=24) | +0.54 [+0.17, +0.86] (n=24) | 8/7/9 |

*Paired by session; mean difference with a bootstrap 95 % interval over the paired sessions.*

### What happened to the atlas's targeted contacts during play

| arm | atlas target mode | proposed | IK-feasible | selected for labelling | executed within budget | realised the target |
|---|---|---|---|---|---|---|
| E — geometry-aware contact atlas (H1) | tip | 576 | 405 | 180 | 133 | 8/133 (6 %) |
| E — geometry-aware contact atlas (H1) | pivot | 574 | 391 | 195 | 144 | 6/144 (4 %) |
| E — geometry-aware contact atlas (H1) | fixture | 286 | 186 | 105 | 79 | 37/79 (47 %) |
| E — geometry-aware contact atlas (H1) | slide | 574 | 354 | 266 | 190 | 151/190 (79 %) |
| F — atlas with shuffled labels (control) | tip | 567 | 378 | 204 | 156 | 6/156 (4 %) |
| F — atlas with shuffled labels (control) | pivot | 561 | 382 | 195 | 153 | 3/153 (2 %) |
| F — atlas with shuffled labels (control) | fixture | 277 | 179 | 90 | 75 | 27/75 (36 %) |
| F — atlas with shuffled labels (control) | slide | 558 | 393 | 196 | 143 | 84/143 (59 %) |
| E, atlas frozen (no online update; diagnostic) | tip | 182 | 126 | 47 | 38 | 0/38 (0 %) |
| E, atlas frozen (no online update; diagnostic) | pivot | 180 | 118 | 52 | 39 | 2/39 (5 %) |
| E, atlas frozen (no online update; diagnostic) | fixture | 88 | 52 | 43 | 37 | 25/37 (68 %) |
| E, atlas frozen (no online update; diagnostic) | slide | 180 | 101 | 86 | 68 | 48/68 (71 %) |
| F, atlas frozen (no online update; diagnostic) | tip | 196 | 142 | 77 | 50 | 0/50 (0 %) |
| F, atlas frozen (no online update; diagnostic) | pivot | 191 | 125 | 58 | 45 | 0/45 (0 %) |
| F, atlas frozen (no online update; diagnostic) | fixture | 98 | 65 | 29 | 22 | 6/22 (27 %) |
| F, atlas frozen (no online update; diagnostic) | slide | 186 | 127 | 80 | 59 | 34/59 (58 %) |

*Arm E puts the atlas's top-2 contacts per target mode first in each decision's pool; the label set then takes 2 random, 2 by model disagreement, 2 by the atlas transfer score, the rest by novelty, plus a fixture floor.*

| arm | atlas target mode | realised, first 2,000 ticks | realised, last 2,000 ticks |
|---|---|---|---|
| E — geometry-aware contact atlas (H1) | tip | 5/66 (8 %) | 3/67 (4 %) |
| E — geometry-aware contact atlas (H1) | pivot | 2/68 (3 %) | 4/76 (5 %) |
| E — geometry-aware contact atlas (H1) | fixture | 15/40 (38 %) | 22/39 (56 %) |
| E — geometry-aware contact atlas (H1) | slide | 81/97 (84 %) | 70/93 (75 %) |
| F — atlas with shuffled labels (control) | tip | 4/75 (5 %) | 2/81 (2 %) |
| F — atlas with shuffled labels (control) | pivot | 2/68 (3 %) | 1/85 (1 %) |
| F — atlas with shuffled labels (control) | fixture | 9/30 (30 %) | 18/45 (40 %) |
| F — atlas with shuffled labels (control) | slide | 41/70 (59 %) | 43/73 (59 %) |
| E, atlas frozen (no online update; diagnostic) | tip | 0/21 (0 %) | 0/17 (0 %) |
| E, atlas frozen (no online update; diagnostic) | pivot | 1/16 (6 %) | 1/23 (4 %) |
| E, atlas frozen (no online update; diagnostic) | fixture | 11/20 (55 %) | 14/17 (82 %) |
| E, atlas frozen (no online update; diagnostic) | slide | 28/38 (74 %) | 20/30 (67 %) |
| F, atlas frozen (no online update; diagnostic) | tip | 0/23 (0 %) | 0/27 (0 %) |
| F, atlas frozen (no online update; diagnostic) | pivot | 0/16 (0 %) | 0/29 (0 %) |
| F, atlas frozen (no online update; diagnostic) | fixture | 3/13 (23 %) | 3/9 (33 %) |
| F, atlas frozen (no online update; diagnostic) | slide | 14/27 (52 %) | 20/32 (62 %) |

*Both play atlases are re-calibrated online on the new tool's own outcomes (each labelled branch is added to a B-local atlas with weight 3), so the shuffled control stops being a no-transfer control as play goes on. Early versus late targeted contacts show how fast that happens.*

### Mechanism test: freeze the atlas during play

| comparison (same tool, scene, seed 1–2) | sessions | first arm: wall targets realised | second arm: wall targets realised | difference [95 % interval] |
|---|---|---|---|---|
| Ez − Fz | 8 | 25/37 (68 %) | 6/22 (27 %) | +42 points [+24, +58] |
| E − F | 8 | 15/34 (44 %) | 18/31 (58 %) | -15 points [-33, -4] |

*Ez / Fz: arms E and F rerun with the atlas frozen (no B-local events, no realisation calibration), decided before any outcome (DESIGN_212_ext2.json). Session-cluster bootstrap.*

### Tips are a property of the state: which decisions offered one

| arm | decision states with at least one tipping branch | tip rate of each proposal family in those states (tips / branches) |
|---|---|---|
| A — uniform feasible contacts | 31/233 (13 %) | arc 27/71; brace 2/4; cov 12/32; drive 4/17; geo 26/62; pivot 0/1; push 2/2; rise 11/35; slide 0/10 · atlas picks made in states where no labelled branch tipped:  |
| D — Phase 2.10 cross-tool library | 28/214 (13 %) | arc 28/56; cov 8/34; drive 2/8; geo 15/34; lib 11/27; push 3/3; rise 16/47; slide 1/6 · atlas picks made in states where no labelled branch tipped:  |
| E — geometry-aware contact atlas (H1) | 26/227 (11 %) | arc 26/57; atlas:fixture 2/9; atlas:pivot 3/13; atlas:slide 2/16; atlas:tip 8/11; brace 1/2; cov 13/21; drive 1/5; geo 11/31; pivot 2/4; rise 10/30; slide 2/7 · atlas picks made in states where no labelled branch tipped: atlas:fixture 70, atlas:pivot 131, atlas:slide 174, atlas:tip 122 |
| F — atlas with shuffled labels (control) | 28/227 (12 %) | arc 18/58; atlas:fixture 1/9; atlas:pivot 5/18; atlas:slide 4/14; atlas:tip 6/20; cov 7/29; drive 1/9; geo 11/28; push 0/2; rise 11/21; slide 0/4 · atlas picks made in states where no labelled branch tipped: atlas:fixture 66, atlas:pivot 135, atlas:slide 129, atlas:tip 136 |

*A decision state offers a tip if any of its labelled branches tipped (a lower bound on availability). Proposal families: arc (rotation arcs), geo (geometric), cov (coverage), rise, lib (D library), atlas:<target mode>.*
**Identical start states.** At decision 0 of a scene the state is identical for all four arms (arm-independent scene seeds). Over 48 such states, tips among the labelled branches: A 39 (in 12 states), D 48 (in 13 states), E 35 (in 13 states), F 35 (in 12 states).


### Discovery curves

(Discovery-curve figure on the page; per-session curves in `results/phase_2_12/e2_summary.json`.)

## E3: flipping — tip onset versus a settled face change

| where | executed branches | tip onset (peak tilt ≥ 25°) | settled face change | onset that fell back |
|---|---|---|---|---|
| E1 pools, new tool B | 1646 | 183 | 169 | 14 |
| E1 pools, source tool S | 1616 | 154 | 142 | 12 |
| E2 play, A — uniform feasible contacts | 1695 | 114 | 100 | 14 |
| E2 play, D — Phase 2.10 cross-tool library | 1569 | 116 | 102 | 14 |
| E2 play, E — geometry-aware contact atlas (H1) | 1678 | 102 | 89 | 13 |
| E2 play, F — atlas with shuffled labels (control) | 1655 | 94 | 73 | 21 |
| E2 play, E, atlas frozen (no online update; diagnostic) | 533 | 16 | 14 | 2 |
| E2 play, F, atlas frozen (no online update; diagnostic) | 530 | 19 | 15 | 4 |
Tip onset almost always ends in a settled face change: 169 of 183 onsets for the new tool and 142 of 154 for the source tool in E1. Falling back is rare, so the flipping problem is reaching a tippable state, not completing the flip. Face-change counts in this table include branches without tool contact (the standing box sometimes falls on its own); mode tables count those as no contact.


## Decision and next experiment
- **Change H1, do not drop transfer.** The atlas carries usable cross-tool information (statements 1, 2, 5), but plain mode-targeting during play spends it in states where the target mode is impossible (4) and the online update dilutes it (5).
- **Next experiment (highest information value):** state-aware transfer play. Atlas frozen (or B-local weight reduced), targeting a mode only where the state can produce it: predicted opportunity from the atlas/B-local density, or an explicit two-step plan that first brings the object into a tippable state. Compare with uniform play and a frozen shuffled control on start states that include tippable poses, and measure rare-mode world-model error on a mode-stratified held-out panel, not the uniform panel of 2.10b.
- **Re-read the 2.10b H1 result:** its shuffled control was not a no-transfer control during play, and its validation panel contained no tipping; the 2.10b numbers stand as measured but do not test H1.
- **Dropped:** E4 (world-model fine-tune), by the pre-registered rule: E2 showed no rare-event difference to learn from.

## Failures and limitations
- **Invalid first E1 run** (robot not restored before the IK walk): discarded, kept in `results/phase_2_12/e1_invalid_no_state_restore/`.
- **Generic instantiation loss:** 43–47 % of sampled contacts admit no tool approach; this limits every arm and is not specific to transfer.
- **Limited objects and states:** two target objects (flat box, wood block), two new tools (banana, sponge), 24 frozen states; tipping is possible in 12 of them, mostly the standing-box poses.
- **High forces in all arms:** about 185–205 of every 1,000 play ticks exceed 45 N between tool and object in every arm, so force does not distinguish the strategies.
- **Videos** are kinematic replays of logged states; the first renders were superseded twice (camera lost the drifting object; outcome label too brief) and are kept in `results/phase_2_12/videos_superseded_*`.
- **Not tested:** downstream MPC success and world-model error for these arms (E4 dropped); real robot.

## Reproduction and provenance
Branch `nov_5_h1_diagnosis_2_12`. Design `results/phase_2_12/DESIGN_212.json` (frozen 15:58 before any outcome; copy in `docs/cross_effector_wm_2_12/`). Code `src/opportunistic_play/diag212/lab.py`, `scripts/v212/` (e1_run212, e2_play212, e1_analyze212, e2_analyze212, video212, page212). Records `results/phase_2_12/e1/<state>/` (pool.json, branches_B/S.json, traj_B/S.npz) and `results/phase_2_12/e2/<arm>/<tool>/<scene>/s<seed>/ds/` (rec, trace, ticks per scene). Summaries `results/phase_2_12/e1_summary.json`, `e2_summary.json`. Decisions, run log, failures and handoff in `docs/cross_effector_wm_2_12/`. Videos copied to `interesting_results/212/`. Simulator: ManiSkill 3 CPU physics; contact forces are simulated impulses converted to newtons.

