# Phase 2.8 reconciled plan (2026-10-31 20:15)
Source: `docs/cross_effector_wm_2_8/PHASE_2_8_CLAUDE_EXECUTION_PLAN.md`. User stop rule: keep going until success reaches 75 %, or the 12-hour deadline (07:50) with an honest report.

Deviations from the source plan, all declared before seeing Phase 2.8 scores:
- Object count holds (15 + 5). Rounds excluded by sphericity > 0.92; cups (0.90) and mug (0.89) stayed eligible. The mug was dropped by near-duplicate / farthest-point selection, not by hand. 077 cube excluded as the earlier task object.
- Metric: plain SO(3) error, no symmetry discount. Box yaw180 stays a real goal (a symmetry-aware metric would make it trivial). Axisymmetric start poses are not used for yaw goals.
- Reorientation goal: ordered pair of settled stable poses, tilt 45-135 deg, tipping COM rise <= 50 mm, drawn with probability proportional to the two poses' quasi-static probabilities. All are geometry-valid alternate stable poses, none is the legacy exact flip90.
- Success requires contact with table or step (no height constant); trials stop 12 ticks after success to save compute, so "final error" is not comparable with earlier phases.
- World model: no contact tokens as inputs at all (stronger than the plan's "privileged channels hidden").
