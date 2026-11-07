# Phase 2.15 run log

- 06:37 t0 (user request 06:15): new environment-constraint tipping primitive, smoke test first; then from-scratch play + world model + V pre-rank + hold + graph cache on the Phase 2.10b official matrix; 12 h budget (to ≈ 18:15); videos. Machine: 2.14 MPC comparison batch still running (8 units), everything else idle.
- 06:42 PLAN_215.md written; wedge family implemented and committed; smoke running (U vs Uw, 3 fixture scenes); GPU trainer timed at 0.24 s/step.
- 06:53 smoke 1: wedge family present (1/13/34 edges) with fixture contact but no face change: arcs rotated in a random direction, contacts could be low on the face, pushes stopped at the constraint. Revised: arc sign toward the fixture, contacts on the upper half of the far face, push continues 3-10 cm past the constraint (depth). Note: a queue .done file from a crashed run silently skipped the rerun once; delete it before relaunching.
