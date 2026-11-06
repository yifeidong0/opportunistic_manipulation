# Phase 2.14 decisions (append-only; each with the evidence used)

## 1. Design freeze (2026-11-06 11:42 CET)
Factors, contexts, budgets, arms, priority weights, transfer windows, metrics, statistics and the MPC manifest rules are frozen in `DESIGN_214.json` before any Phase 2.14 run. Evidence used: Phase 2.13 records only (RESULTS / ITERATION / FAILURES / HANDOFF 213), asset audit (every object loads with ≥ 4 stable poses except the peg test, which was excluded; every tool builds), hardware (CPU-only torch, 19 GB slice). The tuple rule was corrected once before the freeze (the first draft aliased object and fixture).

## 2. Budget amended to 12,000 charged ticks per context (11:52, before any primary run)
The smoke session (U, one scene) measured 5,931 charged ticks for 12 decisions × 8 branches, so the frozen 6,000 would have been a single scene and the archive arms could never restore across scenes. Budget set to 12,000 (≈ 2 scenes, ~24 decisions); transfer windows scale with it (1,200 / 2,400 ticks). Throughput estimate: ~65 s wall per scene unloaded, ~3–6 min per session under 11 parallel units → the 216-session panel fits the 13:34–15:50 window. DESIGN_214.json re-frozen (new sha in the file); no outcome of any arm comparison was seen.

## 3. Descriptor-baseline score put on the predictor's scale (12:49)
The first pilot scene showed the transfer funnel working for the predictor setting (36 retrieved → 27 instantiated → 9 IK-feasible → 9 selected and executed in the 3 window decisions) but the descriptor baseline selecting nothing (scores 0.10–0.15 against a local usefulness rate of 0.5), because its score formula (0.1 + 0.5·useful·e^−d) could not exceed the local rate. Changed to useful·e^−d (same 0–1 scale) before any pilot outcome was read; the two descriptor units were stopped, their partial outputs deleted and re-queued. Evidence used: funnel counts of one scene only.

## 4. Video selection rules (13:00, declared before the panel is complete; partial numbers of 12–20 pairs had been seen, no scene had been looked at)
- **Experiment 1 same-scene video** (U / G0c / Ua / Gg): the first primary context in DESIGN order, seed 1, in which Gg produced at least 2 more tool-induced settled face changes than G0c in that session; scene 0 of that session for all four arms. If none qualifies, the first context in DESIGN order, seed 1, scene 0.
- **Experiment 2 same-scene video** (G0c / Gt / Gts): the first primary context in DESIGN order, seed 1, in which Gt executed at least 2 transferred candidates that reached a new node; scene 0. Fallback as above.
Both are curated examples and are captioned as such. The renderer (video214.py) was verified on a finished context at 13:00 (4 panels, synchronised ticks, simulated forces, 122 s); that test render was deleted so that only rule-selected clips are published.
