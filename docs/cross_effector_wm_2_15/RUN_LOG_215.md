# Phase 2.15 run log

- 06:37 t0 (user request 06:15): new environment-constraint tipping primitive, smoke test first; then from-scratch play + world model + V pre-rank + hold + graph cache on the Phase 2.10b official matrix; 12 h budget (to ≈ 18:15); videos. Machine: 2.14 MPC comparison batch still running (8 units), everything else idle.
- 06:42 PLAN_215.md written; wedge family implemented and committed; smoke running (U vs Uw, 3 fixture scenes); GPU trainer timed at 0.24 s/step.
- 06:53 smoke 1: wedge family present (1/13/34 edges) with fixture contact but no face change: arcs rotated in a random direction, contacts could be low on the face, pushes stopped at the constraint. Revised: arc sign toward the fixture, contacts on the upper half of the far face, push continues 3-10 cm past the constraint (depth). Note: a queue .done file from a crashed run silently skipped the rerun once; delete it before relaunching.
- 06:56 smoke 2 (revised family): pudding box + low step 12 wedge pushes → 6 tip onsets, peak tilt mean 21°, max 42°, none settled on a new face (fell back); turned wall / straight wall: no arc candidates (contact filter too strict) → fallback added, push depth extended to 4–16 cm past the constraint; smoke 3 running. 2.14: r1_m3h on the 2.14 manifest 56.4 % vs M_Gg 50.0 % (−5.5 pp, p = 0.013; DECISIONS 27); MPC pair video rendering.
- 07:00 smoke 3: first settled flat-to-standing face change by the wedge push (pudding box / low step; 7 onsets of 11). Wave 1 launched (12 units).
- 07:11 H1 control launched (7 units); analysis/page/video/QA scripts written; wave-2 list ready; decisions 3-5; handoff rewritten with resume commands.
- 08:31 wave 1 60/60 and control 45/45 COMPLETE (88 min). Models (GPU) and H1 analysis launched; wave 2 deferred (DECISIONS 6).
