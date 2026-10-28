*2026-10-28 16:15, after phase 3 (seed 0, single runs per condition).*

**Recommendation: converge on "environment-enabled dexterity with a teacher-informed search prior". The planner (resting-state search + wrench LP + transition check + CEM) is the method; the role reassignment to fixtures and tools is the demonstrated capability; the teacher's contribution should be reframed from "guidance to follow" to "a prior that orders which contact sequences to try", and tested where search is expensive.**

| rank | direction | reason from the evidence | measurable success criterion |
|---|---|---|---|
| 1 | **Teacher as a search prior, budget-limited** | at k_seq 1 the ranking priors gain +26 (subgoals) / +21 (physics) of 144 starts; at k_seq 4 nothing — the value is in ordering, not in cost terms | over 3 seeds, a teacher-ranked planner at k_seq 1 matches goal-only at k_seq 4 with ≤ 1/3 of its physics rollouts on ≥ 2 tasks |
| 2 | **E5: larger search spaces** | 3–15 goal sequences per box cell leave no room for a prior; the claim needs scenes where the goal-only search cannot afford every candidate | with ≥ 50 goal sequences per cell (more fixtures, depth 5), the teacher prior beats goal only by > 0.15 at equal rollouts |
| 3 | **Multi-effector plans (tool changes)** | the only tile solution is spatula → hook (10/12 in one seed; 0/360 for any single effector) | ≥ 6/12 on 3 seeds for the tile; one task where tool → bare jaw beats both alone |
| 4 | **Friction robustness** | plans are tuned to the nominal friction (0.68 → 0.33 at ×0.6) | robust selection over friction-perturbed starts keeps ≥ 0.6 at ×0.6 |
| – | dropping teacher cost terms (wrench, transitions, J_ref) | no gain at either budget | – |
| – | RL / learned role priors | not before the ranking-prior effect holds over seeds | – |

*Disagreement to keep visible:* the ranking-prior effect is one seed and comes mostly from a few cells (A2 two stops 0 → 12, A2 hook 0 → 7–9); it could shrink with more seeds.
