**Conclusion: supported where a substitute exists, and the robustness cost is real.** On the three box tasks:
- the MANO hand's program keeps 12/12 under every perturbation (robustness 1.00);
- the students that replace its contact roles with a stop, a spatula or a hook keep 0.62–0.85 (per plan; 0.73–0.82 averaged per task).

Where it is measured (box tasks: H5 table), feasibility survives the substitution. Robustness does not.

**Where the cost sits: low friction.** At friction ×0.6:
- box tip: the hand keeps 12/12; the students fall to 0–4/8 (push + stop 4/8, spatula 2/8, hook 1/8);
- box flip: the hook student is the exception (7/8), but its spatula + stop counterpart drops to 1/8.

**Interpretation (author inference):** the hand holds the box between palm and fingers, an internal squeeze. A single pushing contact plus a passive stop cannot produce that; it relies on friction at the pivot, so less friction means slipping instead of tipping.

**Caveats:**
- The teacher is a scripted program optimised in the same simulator. Its drives are force-limited, so the students' 80 N rule does not apply to it.
- The teacher was re-simulated on 12 starts; most student plans were perturbed on 8 starts (oct28).
- Only the five perturbations both can take part in are averaged (friction, mass, start noise); the contact offsets have no hand counterpart.
- One plan per student, no re-planning on either side.

**Where H1 cannot be tested:**
- **Ball, plate:** the hand itself is fragile: the ball 3/12 nominal and 0.12 robustness; the plate 0.62, and 0/12 at friction ×0.6. No student has a working plan to compare.
- **Bar:** only the gripper solves it (12/12), with the same contact pattern as the hand (a grasp), so there is no substitution to test.

**The bar as a control.** The bar is the one task where the student *keeps* the hand's role (a grasp carries and inserts the bar). Its robustness is **0.95** against the hand's 1.00 (11–12/12 under every perturbation, including friction ×0.6). The box students, which *replace* the hand's grasp with a push plus a stop or a tool, keep 0.73–0.82 on average. The robustness cost goes with the substitution, not with the robot or the executor as such. This is one plan per task, so it is a direction, not a measured effect size.
