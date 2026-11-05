# Phase 2.13 plan and gates (relative to t0 = 2026-11-05 21:59:52 CET; deadline 09:59, render stop 09:44)

| clock (CET) | work | gate / status |
|---|---|---|
| 22:00–22:03 | audit, resources | done |
| 22:03 | DESIGN_213.json frozen | done |
| 22:08–22:25 | graph package, play collector, smoke, gate 0, transfer smokes | gate 0 PASS 22:18 |
| 22:26 | play launched: U / S / G0 / G1 / G1s × seeds 1–2 (27 contexts each) | running |
| 22:36– | oracle probes (anchor + first-step contexts, seed 1), render tests, kill test (passed 22:44) | running / done |
| 22:44 | seed 3 launched (declared extension) | running |
| when G1 seed 1 completes (≈ 00:00) | snapshot s2; MPC M0 / M1 / M2 on MANIFEST_213 (gate g3: same WM, same scored count); final videos | pending |
| when seeds 1–2 complete | analysis, figures, page; gate g2 decision on the WM fine-tune (U vs G1 data, seed-3 held out) | pending |
| 05:30 | freeze graph data and comparisons | — |
| 09:15 | freeze controllers / evaluation results | — |
| 09:44 | render stop; QA, RESULTS / HANDOFF final | — |

Must-have: paired U / S / G0 / G1 / G1s on the 3×3×3 curriculum; graph schema and coverage curves; 27-context hero montage with reset slates; 20-edge microscope; aligned-graph comparison; honest RESULTS_213.md; no OOM. Next: G1 vs G1s (frozen vs shuffled); graph-MPC vs baseline with the same WM; WM prediction on rare modes. Optional (not planned to run): 8/8/8 and 4/4/4, GW graph distance, graph encoder.
