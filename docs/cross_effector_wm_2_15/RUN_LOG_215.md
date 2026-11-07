# Phase 2.15 run log

- 06:37 t0 (user request 06:15): new environment-constraint tipping primitive, smoke test first; then from-scratch play + world model + V pre-rank + hold + graph cache on the Phase 2.10b official matrix; 12 h budget (to ≈ 18:15); videos. Machine: 2.14 MPC comparison batch still running (8 units), everything else idle.
- 06:42 PLAN_215.md written; wedge family implemented and committed; smoke running (U vs Uw, 3 fixture scenes); GPU trainer timed at 0.24 s/step.
- 06:53 smoke 1: wedge family present (1/13/34 edges) with fixture contact but no face change: arcs rotated in a random direction, contacts could be low on the face, pushes stopped at the constraint. Revised: arc sign toward the fixture, contacts on the upper half of the far face, push continues 3-10 cm past the constraint (depth). Note: a queue .done file from a crashed run silently skipped the rerun once; delete it before relaunching.
- 06:56 smoke 2 (revised family): pudding box + low step 12 wedge pushes → 6 tip onsets, peak tilt mean 21°, max 42°, none settled on a new face (fell back); turned wall / straight wall: no arc candidates (contact filter too strict) → fallback added, push depth extended to 4–16 cm past the constraint; smoke 3 running. 2.14: r1_m3h on the 2.14 manifest 56.4 % vs M_Gg 50.0 % (−5.5 pp, p = 0.013; DECISIONS 27); MPC pair video rendering.
- 07:00 smoke 3: first settled flat-to-standing face change by the wedge push (pudding box / low step; 7 onsets of 11). Wave 1 launched (12 units).
- 07:11 H1 control launched (7 units); analysis/page/video/QA scripts written; wave-2 list ready; decisions 3-5; handoff rewritten with resume commands.
- 08:31 wave 1 60/60 and control 45/45 COMPLETE (88 min). Models (GPU) and H1 analysis launched; wave 2 deferred (DECISIONS 6).
- 08:33 H1 analysis: G0cw − G0c (45 fixture pairs) face changes +7.0 [−0.2, +14.0], fixture-assisted +12.1 [+5.4, +18.6], transitions +4.1, nodes +1.4 n.s., flat→standing null; step +17.3, turned wall +10.1, straight wall −6.3 face changes. WM training 1.73 M ticks; pair clips rendering; benchmark auto-launch armed.
- 09:08 artifact v1 published (14ErBsyFKnPTSrgAsWw1to); wm_err: w215 worse than c5w (1.21 vs 1.03 @30); nograph queue stopped, r1_wedge (face strata) launched; w215c continuation planned (DECISIONS 7).
- 10:06 w215c held-out 1.083 → switch (DECISIONS 8); main eval restarted as ours215c (12 units), ablations ours215c_nowedge / r1_wedge 4 units each; 252 + 38 w215 records archived.
- 10:12 hourly report loop relaunched with a 6 GB cap (first launch at 2 GB was OOM-killed by the summary step); queues: ours215c 12 units, ours215c_nowedge 4, r1_wedge 4.
- 11:53 user at the desktop (Chrome, sluggish): queue limits lowered 12/4/4 → 8/2/2 units and the launch gate raised to 8 GB free; running trials finish on their own (no unit killed).
- 12:02 funnel diagnostic: wedge proposed 31k / executed 54 on 2,107 face decisions; nowedge ablation stopped (84 records kept), ours215c_wedgeforce launched on 2 units (DECISIONS 9).
- 12:15 user away for the afternoon: queue limits raised 8/2/2 → 10/3/3 (gate 8 GB free kept); new directions received (tool-geometry primitives, play→MPC gap, 3x3 mosaics) → PLAN_215B.md
- 12:33 pom215 done (6 min); ours215c_pom215 face-with-fixture launched (3 units); main lowered to 7 units.
- 13:08 A2 audit done (DECISIONS_215B 6); pom215 evaluation raised to 5 units (audit units freed).
- 13:47 memory pressure (oomd killed one wedgeforce unit at 13:45): wmonly variant stopped at 22 records (null so far: 0.0 pp on 21 pairs); 18 units remain.
- 14:40 reports rebuilt (ours215c 966/1,080; pom215 93; wedgeforce 93; r1_wedge 189).
