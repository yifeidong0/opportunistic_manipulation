**Conclusion:** the evidence supports H2, H3 and H5, supports H1 with a measured robustness cost, and supports H4 only for systematic error. Two of the seven benchmark tasks stay out of reach at every resource level:
- **Ball:** an accessibility failure of the arm's approach.
- **Plate:** no thickness up to 50 mm makes it reliable.

A third, the **tile**, fails for every single effector and is reached only with a tool change.

All numbers below are single runs (seed 0) with 12 held-out starts each, in simulation, except the 17 cells of the seed check (3 seeds).

| hypothesis | verdict | strongest evidence | what would overturn it |
|---|---|---|---|
| **H1** roles substitutable, robustness cost | supported for box-like reorientation | box tip / flip / turn: gripper alone 0/12 → 12/12 with a stop or a tool; hand robustness 1.00 vs substituting students 0.73–0.82 on the same perturbations, the gap at low friction; control: the bar student keeps the hand's grasp and keeps 0.95 | a student matching the hand under friction ×0.6 with ≥ 5 seeds |
| **H2** sequential replaces simultaneous | supported for the two in-air turns | box turn: one tip over a stop replaces the in-air turn (12/12 with one action); tile: only a two-tool sequence works (10/12); box flip needs a resting intermediate for every embodiment (no single-action plan) | a single-action student solving the tile, or the in-air turn failing with the stop |
| **H3** connectivity, not modes alone | supported | runs with a sequence validated action by action: mean success 0.65, 49 of 68 ≥ 6/12; LP-feasible but not validated: 0.10 (8 of 74); no path or no feasible contact: 0 of 23 | many validated runs failing held-out, or unvalidated ones succeeding |
| **H4** passive constraints lower the precision needed | partly: systematic error yes, random error no | 1 cm pose bias: fixture plans 0.92 vs 0.68 (bar insertion 12/12 → 0/12); pose noise 2 mm: 0.12 vs 0.38; start noise ×3: 0.47 vs 0.82 | the same comparison with correlated noise and more plans per group |
| **H5** resource-dependent boundary | supported | box size × friction (3 seeds per cell): grasp has a sharp boundary at the jaw opening (32–36/36 → 0/36), the spatula covers all 8 cells at ≥ 24/36, a fixed stop works only near its design size; ball and plate unreachable at every resource level; R0 → R1 / R2 gains repeat over 3 seeds (0/36 → 35–36/36) | a resource level that solves the ball or plate after the approach is made collision-aware |

The sections below give each claim with its table. Design proposers (rules, random, two local LLMs) and planner v3 follow after the hypotheses.
