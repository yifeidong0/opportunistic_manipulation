**Conclusion: three experiments decide whether the boundary claim holds.** Run them in this order. Each has a baseline, a control and a go / no-go criterion.

| # | experiment | baselines and controls | metric | go / no-go |
|---|---|---|---|---|
| 1 | **Seeded boundary maps.** Box size × friction (8 cells, 4 students; 3 seeds done this stage, extend to 5); add μ 1.0 and a 5th size; add one non-box family (a cylinder lying → standing) | gripper alone (R0) as the lower baseline, the MANO teacher on the same starts as the upper reference; 5 seeds per cell | held-out success with Wilson 95 % intervals; union coverage per resource level | **go** if ≥ 1 boundary per family is separated by non-overlapping intervals; **no-go** for the boundary claim if seed variance swamps every difference (as the 7/12 vs 12/12 single-run spread warns) |
| 2 | **Placement-robustness of the working designs** (*first pass done this stage: go on box tip and turn, plate inconclusive; see Placement robustness*). Next: seeds, low friction, box flip's staged stops, plate with walls on both sides | the hand-made placement (1 mm, 12 mm) as the reference point; random placements as the control | fraction of the grid with ≥ 9/12; the same under friction ×0.6 | **go** (H1 "substitution is robust") if the working region is ≥ 1 cm wide in offset at nominal friction; report as negative if it collapses to a point |
| 3 | **Accessibility vs physics on the ball and plate.** Collision-aware approach (approach from the travel direction, keep the arm outside a margin around the object); ball start 10 cm further from the base | current executor (approach knocks the ball) as baseline; ball with damped rolling as a control | fraction of rollouts in which the planned contact is reached before the object moves > 2 cm; held-out success | **go** if the planned contact is reached in ≥ 90 % of rollouts; then any remaining failure is a physical boundary, otherwise the ball result stays an executor limitation |

**Secondary experiments, after these three:**
- the design proposers with simulation feedback (3 seeds, equal screen budget);
- H4 with correlated perception noise (a random walk instead of white noise);
- the teacher under the same control degradations (needs a hand tracker, not the scripted program).
