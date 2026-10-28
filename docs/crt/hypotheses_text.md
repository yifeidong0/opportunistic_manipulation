*2026-10-28 16:00, v2 seed 0, the 13 cells with a success (A1–A3; jaw + stop / stops, spatula, hook, rod). One run per cell and arm: every difference is a single-run outcome, so read the totals, not single cells.*

**Conclusion: the teacher does help — but only as a prior on which sequence and contact to try, and only when the planner cannot afford to try them all. With the v2 budget (4 candidates refined) no teacher arm beats goal only; with one candidate (k_seq 1) the arms that change the ranking gain up to +26 of 144 held-out starts, while arms that only add teacher-matching cost terms gain nothing. So hypothesis A explains the null result, B holds for single cells, and C holds in a specific form: physics-level information (object–environment constraints) is as useful as subgoals as a ranking prior, and useless as a cost term.**

| teacher information | how it enters | k_seq 4: minus goal only (of 156) | k_seq 1: minus goal only (of 144) |
|---|---|---|---|
| roles (v2) | ranking by contact-episode types + role-similarity cost | −14 | +9 |
| subgoals (v2) | ranking by the teacher's resting states | −23 | **+26** |
| trajectory (v2) | object-path cost + the teacher's path as a candidate | −12 | −13 (of 132) |
| constraints (C) | ranking by pivot edge / axis in the object frame + contact choice biased to the teacher's line of action | −21 | +10 |
| wrench (C) | cost: hand force direction and environment weight share vs the teacher's | −5 | −3 |
| transitions (C) | cost: tilt and centre-of-mass margin at each make / break vs the teacher's | −11 (of 144) | +1 |
| physics (C) | constraints ranking + wrench + transitions costs | −24 | **+21** |

- **A — the search is easy, the budget generous.** The search finds 3–15 goal sequences per box cell, and goal only already ranks a working one first in 9 of 12 cells; with 4 candidates refined, the useful one is always among them, so a prior can only cost (it pulls samples toward its favourite). With one candidate the ranking decides, and goal only drops from 116/156 to 84/144.
- **B — the human strategy can mislead.** Cells where the teacher's favourite is wrong for the robot lose heavily (A2 spatula on the table: subgoals 0/12 at k_seq 4, the teacher's tipping direction; A1 hook: trajectory 0/12). At k_seq 1 the same priors win more often than they lose.
- **C — which information carries the value.** The two arms that only add teacher-matching cost terms to the refinement (wrench, transitions) do not help at either budget: shaping the CEM toward the teacher's forces or transition timing does not make a different embodiment succeed. The arms that change *which sequence is tried* do: subgoals (where the object rests in between) and physics / constraints (about which edge, in which direction, the object pivots). The clearest case is A2 with two staged stops at k_seq 1: goal only ranks sideways double tips first and fails (0/12); subgoals, constraints and physics put the teacher-like "tip over the stop, then over the edge" first and succeed (12/12, 11/12, 12/12). Post hoc, the physics similarities of a run's motion to the teacher's correlate with its success within the same student (Spearman ρ 0.24–0.51 on A1–A2) more than the role similarity does (−0.05 to 0.15) — confounded, since a failed rollout barely moves the box.
- **Not yet tested:** the value of the teacher when the search space is large (E5), and whether the k_seq 1 gains survive more seeds.
