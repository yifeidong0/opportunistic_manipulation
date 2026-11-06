# Phase 2.14 run log

- 11:34 t0. Machine idle (no bdex units), 63 GB disk, slice 19 GB max; torch CPU-only although an RTX 3080 (8 GB) is present.
- 11:40–12:05 assets audited (12 objects load; 6 tools build incl. scissors / knife / large clamp); Phase 2.13 timings read (4k-tick session 190–250 s at 10–11 units; MPC trial 72 s; WM 600 steps ≈ 1.5 h).
- 12:10 DESIGN_214.json frozen (27 contexts: 18 primary balanced sparse + 9 OOD; seeds 1–3; 6,000 ticks; 12 decisions per scene; archive priority weights; transfer windows; MPC manifest rules).
- 11:52 smoke: U scene = 5,931 ticks / 65 s / 576 MB RSS → budget amended to 12,000 (DECISIONS 2), design re-frozen.
