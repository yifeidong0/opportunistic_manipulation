# Phase 2.14 decisions (append-only; each with the evidence used)

## 1. Design freeze (2026-11-06 11:42 CET)
Factors, contexts, budgets, arms, priority weights, transfer windows, metrics, statistics and the MPC manifest rules are frozen in `DESIGN_214.json` before any Phase 2.14 run. Evidence used: Phase 2.13 records only (RESULTS / ITERATION / FAILURES / HANDOFF 213), asset audit (every object loads with ≥ 4 stable poses except the peg test, which was excluded; every tool builds), hardware (CPU-only torch, 19 GB slice). The tuple rule was corrected once before the freeze (the first draft aliased object and fixture).

## 2. Budget amended to 12,000 charged ticks per context (11:52, before any primary run)
The smoke session (U, one scene) measured 5,931 charged ticks for 12 decisions × 8 branches, so the frozen 6,000 would have been a single scene and the archive arms could never restore across scenes. Budget set to 12,000 (≈ 2 scenes, ~24 decisions); transfer windows scale with it (1,200 / 2,400 ticks). Throughput estimate: ~65 s wall per scene unloaded, ~3–6 min per session under 11 parallel units → the 216-session panel fits the 13:34–15:50 window. DESIGN_214.json re-frozen (new sha in the file); no outcome of any arm comparison was seen.
