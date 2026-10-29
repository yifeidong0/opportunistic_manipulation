**Recommendation: make the resource-dependent boundary map the paper (approach A), strengthen it with placement-robustness sweeps (C), and keep the design proposers as one comparison, not the contribution.**

| rank | approach | why | measurable success criterion |
|---|---|---|---|
| 1 | **A. Boundary map** (task families × resource levels, physics-verified) | the only result not already in the literature; the box family already shows complementary regions (grasp / stop / spatula) and a measured robustness cost | ≥ 3 task families, 5 seeds per cell, a boundary that moves with resources (Wilson 95 % intervals not overlapping across at least one boundary per family) |
| 2 | **C. Placement-robustness of designs** | turns "a design exists" into "how large is the set of working designs"; the first pass found a 2 cm working band for low stops (box tip, turn) | the fraction of a fixture's parameter box that keeps ≥ 9/12, reported per task; a stop whose working region is wider than 1 cm |
| 3 | **Fix accessibility in the executor** (collision-aware approach) | the ball fails before the planned contact; until this is fixed, its boundary measures the executor, not extrinsic dexterity | ball family: any cell ≥ 6/12, or traces showing the planned contact is reached and the failure is elsewhere |
| 4 | **B. LLM proposer with simulation feedback** | at equal budget, rules and the named Qwen2.5 matched the hand on 2–3 tasks; a feedback loop is cheap to add | beats the rule proposer on ≥ 2 tasks at equal screens, 3 seeds |
| 5 | **D. Closed-loop policy** | needed before hardware; the open-loop result (H4) says filtering matters more than feedback gain | robustness ≥ hand robustness on one box task |

Stop approach E (more teacher information) for now. oct28 showed the teacher helps only as a ranking prior, and this stage did not need the teacher to find the strategies, except as input to the rule proposer.
