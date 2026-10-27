1. (done 16:30) E1/E2 with two seeds. Next: a third seed for the 9 path-dependent plans (plan-level significance needs ≈ 3× the plans).
2. (this week) Evaluate every reported plan in fresh simulators (one simulator per rollout), not only in the pool — §3.9 shows the pool can turn 0/13 into 2/12.
3. (next week) Report strict tracking (whole motion) as the primary metric everywhere; the mean-error criterion hides skipped excursions (§3.8).
4. (next week) In-rollout re-planning: re-run module 3 from the measured state when the error exceeds 2 cm or 15° (the tracker only re-anchors per segment and recovers a lost contact). Criterion: median strict success over the 11 students ≥ 4/12 on three of four teachers.
5. (next week) E3 on the GPU solver and under perturbations, before any robustness claim.
6. (two weeks) Ordered two-contact search in module 3 (tip-then-slide-under, drag-then-tilt as a first-class sequence rather than a probe hybrid) — the non-prehensile cylinder lift needs it; sliding and rolling contacts as module-3 states for the ball.
7. (two weeks) E4: more teachers, including our own table-top videos with a top-down camera (the ball video's side view forced the palm-to-table assumption).
8. Do **not** build yet: RL / residual policies, contact-implicit optimisation, hardware, more tools; no further W variants until a third seed shows a consistent W effect (E1, E2).
