Conclusion: confirm the ranking-prior effect over seeds and at matched rollouts, then grow the search space; keep the tool-change capability and fix friction robustness — no learning yet.

1. **(next)** Seeds 1–2 of the k_seq 1 comparison for goal, subgoals, constraints and physics on the 13 cells, plus a goal-only k_seq 4 reference with matched rollouts. Criterion: section 6, rank 1.
2. **(next)** E5 scene family (extra fixtures and distractor stops, depth 5) where goal-only cannot screen every sequence. Criterion: section 7.
3. **(next)** Tool changes: more seeds for the tile (5 runs so far: 21/60, 0–10/12 per run; 3.10), and a task designed so the tool phase and the bare-jaw phase are both necessary (e.g. a spatula lifts a flat object onto an edge, the jaw grasps it). Criterion: ≥ 6/12 over seeds.
4. **(this week)** Friction-robust selection (robust starts with friction ×0.6–1.4) and the planner fixes found in phase 3: dense support points in the LP screen (overhang), an IK check in the geometry screen.
5. **(this week)** Plate, ball, wall: one contact switch inside a merged 180° action; climb failure analysis; a compliant (force-limited) wall push.
6. **(this week)** E4 hardware check of the stop tip and the staged-stop flip.

**Done in phase 3:** gallery and teacher → students videos with per-body role-coloured wrenches, role timelines, mode changes and role mapping; hypotheses A–C (the teacher helps only as a budget-limited ranking prior); pipeline ablation (every stage needed); perturbation robustness; multi-effector plans with tool changes.

**Do not build yet:** learned role priors or RL shaping from teacher roles; more teacher cost terms (they did not help); D (ring) before E5.
