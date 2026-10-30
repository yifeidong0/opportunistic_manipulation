# Phase 2.3 decisions

| time | decision | evidence |
|---|---|---|
| 18:44 | Gate 1 goes first (fixture-aware start distribution), gate 2 (contact-phase executor) second | generic play touches the fixture in 7 % of ticks vs 18 % for the 2.1 hand-designed play and produces 5x fewer flips per tick; on hard effectors 76 % of flip failures are "tilted but stuck" or "never tilted" (taxonomy, 40 trials) |
| 19:32 | contact-phase executor v1 not adopted | gate 2 flip cells: no gain for the library selector, oracle drops 40 -> 13 % with the executor (same proposals) |
| 19:35 | start-distribution change not adopted alone | gate 1: no increase in flips / useful fixture events per tick on 3 of 4 effectors (3 seeds) |
| 20:05 | adopt fixture-aware proposals for play; drop the contact-phase executor | gate 1b fixture-event metrics (3 seeds); gate 2/2b flip cells and matched oracle |
| 20:48 | adopt contact-matched retrieval; run gate 6 = fixture-aware play records + matched retrieval, library-only and hybrid | gate 3 held-out +11 points, in-domain unchanged |
| 21:25 | close Phase 2.3; hand off with generic primitive + library + matched retrieval as baseline; next levers: pivot completion controller on tilt rate, reachability-aware proposals, object transfer | gate 6 fixed-protocol numbers equal to Phase 2.2 within noise; flip taxonomy; prism check |
