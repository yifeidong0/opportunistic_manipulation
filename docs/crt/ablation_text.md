*2026-10-28 14:45, seed 0, goal arm, 8 cells with a success (A1: jaw + stop, spatula, hook, rod + stop; A2: jaw + two stops, spatula + stop, hook; A3: jaw + stop). One run per cell and condition.*

**Conclusion: every stage of the pipeline earns its place; refinement (CEM) and the multi-step search matter most, the wrench LP matters for tools, the transition check least.** Held-out success without a force flag, summed over the 8 cells (96 starts):

| condition | what is removed | success | where it fails |
|---|---|---|---|
| full pipeline | – | **80/96** | rod + stop (0/12; reaches the goal only with > 80 N) |
| no transition check | each action's short physics check; contact 0, ranking-only prior | 53/96 | hook (12 → 0), jaw + two stops (12 → 1) |
| one candidate (k_seq 1) | all but the top-ranked sequence | 49/84 | jaw + two stops and hook on the flip (→ 0): the top-ranked sequence does not work |
| no wrench LP | contacts from geometry only (reach, approach, collision), ranked by push direction | 41/96 | every tool on the open table (spatula, hook: 12 → 0); pushes against a stop keep 8/12 |
| no multi-step search | one direct action from start to goal pose | 29/96 | every flip and the in-air task: no plan (a 180° turn needs an intermediate rest) |
| no CEM | parameter means and random draws straight to robust selection | 23/96 | everything but the stop pushes (7/12) |

- **Cost.** The full pipeline needs 128–144 physics rollouts and 5–14 min per run on this machine (shared); allocation (the LP screen) is the largest single stage (≈ 40 % of the wall clock). Removing the transition check saves 20–36 rollouts; removing CEM saves 80.
- **Contact-mode diversity** among validated or goal-reaching rollouts is reported in the tables below; read it against the noise floor (held-out rollouts of one fixed plan already show 4–12 distinct role sequences, because labels flicker at mode boundaries).
- **Robustness to perturbations: lower friction is the weak point.** Mean success over the 80 perturbed runs (every arm of these cells at k_seq 4 and 1; 8 starts per perturbation): unperturbed 0.68, **friction ×0.6: 0.33**, start noise ×2: 0.56, contact ±5 mm: 0.62, friction ×1.4: 0.62, mass ×0.7 / ×1.3: 0.69 / 0.64. The plans rely on the object sticking at its pivot; mass hardly matters. By arm, robustness follows held-out success (tables below): no teacher arm is consistently more robust than goal only (e.g. A1 hook: goal 0.77, trajectory 0.05; A2 two stops: goal 0.64, subgoals 1.00).
