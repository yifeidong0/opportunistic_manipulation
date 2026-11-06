# Phase 2.14 decisions (append-only; each with the evidence used)

## 1. Design freeze (2026-11-06 11:42 CET)
Factors, contexts, budgets, arms, priority weights, transfer windows, metrics, statistics and the MPC manifest rules are frozen in `DESIGN_214.json` before any Phase 2.14 run. Evidence used: Phase 2.13 records only (RESULTS / ITERATION / FAILURES / HANDOFF 213), asset audit (every object loads with ≥ 4 stable poses except the peg test, which was excluded; every tool builds), hardware (CPU-only torch, 19 GB slice). The tuple rule was corrected once before the freeze (the first draft aliased object and fixture).
