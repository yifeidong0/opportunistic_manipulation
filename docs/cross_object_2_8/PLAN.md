# Phase 2.8 reconciled plan (2026-10-31 20:15)
Source: `docs/cross_effector_wm_2_8/PHASE_2_8_CLAUDE_EXECUTION_PLAN.md`. User stop rule: keep going until success reaches 75 %, or the 12-hour deadline (07:50) with an honest report.

Deviations from the source plan, all declared before seeing Phase 2.8 scores:
- Object count holds (15 + 5). Rounds excluded by sphericity > 0.92; cups (0.90) and mug (0.89) stayed eligible. The mug was dropped by near-duplicate / farthest-point selection, not by hand. 077 cube excluded as the earlier task object.
- Metric: plain SO(3) error, no symmetry discount. Box yaw180 stays a real goal (a symmetry-aware metric would make it trivial). Axisymmetric start poses are not used for yaw goals.
- Reorientation goal: ordered pair of settled stable poses, tilt 45-135 deg, tipping COM rise <= 50 mm, drawn with probability proportional to the two poses' quasi-static probabilities. All are geometry-valid alternate stable poses, none is the legacy exact flip90.
- Success requires contact with table or step (no height constant); trials stop 12 ticks after success to save compute, so "final error" is not comparable with earlier phases.
- World model: no contact tokens as inputs at all (stronger than the plan's "privileged channels hidden").

## Deviations added during the run (2026-10-31, evening)

| What | Why | Effect on claims |
|---|---|---|
| Rotation-following contacts (`play/arc.py`), friction-drive contacts, closed-loop servo | Proposals limited success even with exact physics: oracle ranking on the old proposals gave 11/21 | New primitive family, geometry only; no goal class, no object or tool name |
| Primitive outcome model as main learned ranker | Tick-level W28 and W-obj did not beat persistence by a useful margin at the ranking horizon | W28-S stays as the Stage B deliverable and a dev comparison; the ablation row "library vs WM vs simulator" stays |
| Practice data with self-sampled goals on training objects | The outcome model needs data from the planner's proposal distribution; a decision state yields a dozen labelled proposals | This data is goal-directed, not goal-free. Frozen starts and goals are never used; sealed objects are refused by the script. Reported as a separate data source |
| Settle needs 3 consecutive ticks below tolerance, up to 60 ticks; invalid start replaced by the next frozen start of the same goal | One-tick check passed marginally stable cups at their zero-velocity reset frame | Applies to every method on the frozen benchmark; invalid starts stay in the tables |
| Held rate reported beside the plan's success metric | 4 of 25 oracle successes passed through the goal and left it within the 12-tick hold | The stop rule stays on the plan's metric, the held rate is shown next to it everywhere |

## Deviation added 2026-11-01, by the user

Round cans (tomato soup, master chef) leave the benchmark for training and evaluation; see `EXCLUDED.json`. This overrides the plan's rule against dropping hard cells. Bars now read 70 % on 14 training objects and 60 % on unseen objects. Results on the full set stay on record beside the new rows, and models that were trained with the tomato can are labelled as such.
