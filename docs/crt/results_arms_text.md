*Final for this stage (2026-10-28): seed 0, one run per student and arm, k_seq 4. Seeds 1–2 were not run: after seed 0 the budget went to phase 3 (hypotheses A–C, ablation, robustness, tool changes, 3.8–3.10). The budget dependence (k_seq 1) and the physics-teacher arms are in 3.8.*

**Conclusion (k_seq 4): no teacher-informed arm beats goal only; the subgoals arm is worse on the box flip.** Paired run-level differences to goal only on matched (student, seed) cells:

- **A1 box tip (8 cells):** roles −0.02 [−0.10, +0.05], subgoals +0.00 [−0.16, +0.19], trajectory −0.10 [−0.39, +0.08], all +0.05 [−0.13, +0.30].
- **A2 box flip (8 cells):** roles −0.09 [−0.21, +0.03], **subgoals −0.26 [−0.50, −0.06]**, trajectory −0.06 [−0.21, +0.09], all −0.18 [−0.52, +0.09]. *Inference, not tested:* ranking by the teacher's intermediate rest favours sequences that pass through the teacher's state over the stop sequences that work for this jaw.
- **A3 box turned in the air (4 cells):** roles −0.06 [−0.19, +0.00], subgoals +0.04 [+0.00, +0.12], trajectory and all +0.08 [+0.00, +0.25] — every interval touches 0. The teacher-path candidate was never feasible for the jaw (0 of 4 runs), as expected when the student cannot carry the box, so the trajectory arm is goal + J_ref here.
- **F ball:** everything ≈ 0 (one success in 360 starts). **B tile, C plate:** no (student, seed) cell in which every arm has a plan.
- **The teacher's path, where the student can follow it:** in the trajectory arm the path was kept as a candidate in 6 of 8 A1 runs and 7 of 8 A2 runs; runs that kept it succeeded on 34/72 (A1) and 48/84 (A2) starts, runs that did not on 0/24 and 0/12 — but the arm as a whole does not beat goal only, because the searched sequences do as well.

The headline table compares arms on matched cells; the second table counts every run, with a run without a plan as 0 successes.
